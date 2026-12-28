#!/usr/bin/env python3
"""Синхронизация скиллов Hermes и SOUL.md с базой знаний prompts-kb.

Раскладка репо зеркалит Hermes: agents/skills/<категория>/<имя>/, поэтому
отдельный файл-маппинг не нужен — категория берётся из пути.

Режимы: status, diff, restructure, pull, export, verify.
Только стандартная библиотека. Весь вывод в консоль — ASCII (кириллица только
в комментариях и в содержимом файлов/коммитов), чтобы Windows-консоль не ломала
кодировку.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

DEFAULT_REPO = "Hermes-Bugaev-RV/prompts-kb"
DEFAULT_BASE = "main"
DEFAULT_SKILLS_REL = "agents/skills"
DEFAULT_SOUL_REPO_REL = "agents/hermes-agent/SOUL.md"
DEFAULT_SOUL_LOCAL_REL = "SOUL.md"
INDEX_REL = "INDEX.md"
CONTRIBUTING_REL = "CONTRIBUTING.md"
INDEX_SKILLS_HEADING = "## Скиллы (пакеты)"

# Мусор, который не синхронизируем: иначе каждый запуск скриптов скилла
# порождает ложные расхождения и мусорные файлы в PR.
JUNK_NAMES = {"__pycache__", ".DS_Store", ".git", ".pytest_cache", ".mypy_cache"}
JUNK_SUFFIXES = {".pyc", ".pyo", ".swp"}

COMMIT_SUBJECT = "chore(kb): синхронизирует скиллы и SOUL.md с локальными версиями"
RESTRUCTURE_SUBJECT = "refactor(kb): раскладывает скиллы по категориям"


class SyncError(Exception):
    """Ошибка, которую показываем пользователю как есть."""


# ---------------------------------------------------------------- окружение


def hermes_home() -> Path:
    """Домашний каталог Hermes: env важнее платформенного дефолта."""
    env = os.environ.get("HERMES_HOME")
    if env:
        return Path(env)
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "hermes"
    return Path.home() / ".hermes"


def default_workdir(home: Path) -> Path:
    """Рабочий клон держим в кэше Hermes: повторные запуски не перекачивают репо."""
    return home / "cache" / "prompts-kb-sync"


def repo_url(repo: str) -> str:
    """GitHub-слаг, полный URL или локальный путь (для зеркал и тестов)."""
    if repo.startswith(("http://", "https://", "git@", "ssh://")):
        return repo
    local = Path(repo).expanduser()
    if local.exists():
        return str(local)
    return "https://github.com/%s.git" % repo


def run_git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise SyncError(
            "git %s failed (rc=%d): %s"
            % (" ".join(args), proc.returncode, (proc.stderr or "").strip())
        )
    return proc


def ensure_clone(workdir: Path, repo: str) -> Path:
    """Полный клон (не shallow): shallow-репозиторий нельзя запушить новой веткой."""
    repo_dir = workdir / "repo"
    if not (repo_dir / ".git").exists():
        workdir.mkdir(parents=True, exist_ok=True)
        run_git(["clone", repo_url(repo), str(repo_dir)], workdir)
    run_git(["fetch", "origin", "--prune"], repo_dir)
    return repo_dir


def ahead_branches(repo_dir: Path, base: str) -> list[dict]:
    """Ветки origin, в которых есть коммиты впереди origin/<base> — незамерженные PR.

    status/pull сравнивают только с origin/<base>, поэтому такие ветки иначе
    остаются невидимыми: пока PR не влит, в базе для локальной установки их нет.
    """
    base_ref = "origin/%s" % base
    refs = run_git(
        ["for-each-ref", "--format=%(refname)", "refs/remotes/origin"], repo_dir, check=False
    )
    out: list[dict] = []
    for ref in (refs.stdout or "").split():
        if ref == "refs/remotes/origin/HEAD" or ref == "refs/remotes/" + base_ref:
            continue
        cnt = run_git(["rev-list", "--count", "%s..%s" % (base_ref, ref)], repo_dir, check=False)
        if cnt.returncode != 0:
            continue
        try:
            ahead = int((cnt.stdout or "0").strip() or 0)
        except ValueError:
            continue
        if ahead:
            out.append({"branch": ref[len("refs/remotes/origin/"):], "ahead": ahead})
    return sorted(out, key=lambda item: (-item["ahead"], item["branch"]))


def print_ahead_warning(ahead: list[dict], base: str) -> None:
    if not ahead:
        return
    listed = ", ".join("%s (+%d)" % (a["branch"], a["ahead"]) for a in ahead)
    print("WARNING: branch(es) ahead of origin/%s: %s" % (base, listed))
    print(
        "         status and pull compare against origin/%s only; merge those branches first"
        " or pass --base <branch>" % base
    )


def make_snapshot(repo_dir: Path, workdir: Path, ref: str) -> tuple[Path, str]:
    """Распаковка архива ref в отдельный каталог.

    Рабочее дерево клона не трогаем: в нём могут лежать ветки экспорта, а
    сравнение обязано идти по pristine-состоянию base-ветки.
    """
    sha = run_git(["rev-parse", ref], repo_dir).stdout.strip()
    dest = workdir / ("snapshot-%s" % sha[:12])
    if not dest.exists():
        tar_path = workdir / ("snapshot-%s.tar" % sha[:12])
        run_git(["archive", "--format=tar", "--output=%s" % tar_path, ref], repo_dir)
        dest.mkdir(parents=True)
        with tarfile.open(tar_path) as tf:
            try:
                tf.extractall(dest, filter="data")
            except TypeError:  # Python < 3.12 без фильтра
                tf.extractall(dest)
        tar_path.unlink()
    return dest, sha


# ---------------------------------------------------------------- сравнение


def is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8000]


def normalize(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def walk(root: Path) -> dict[str, Path]:
    """Относительные пути файлов без мусора."""
    out: dict[str, Path] = {}
    if not root.is_dir():
        return out
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in JUNK_NAMES for part in rel.parts):
            continue
        if p.suffix.lower() in JUNK_SUFFIXES:
            continue
        out[rel.as_posix()] = p
    return out


def file_status(repo_file: Path | None, local_file: Path | None) -> str:
    if repo_file is None:
        return "extra-local"
    if local_file is None:
        return "missing-local"
    raw_repo = repo_file.read_bytes()
    raw_local = local_file.read_bytes()
    if raw_repo == raw_local:
        return "identical"
    if normalize(raw_repo) == normalize(raw_local):
        return "eol-only"
    return "content-diff"


def compare_object(obj: dict) -> dict:
    repo_path: Path = obj["repo_path"]
    local_path: Path = obj["local_path"]
    if not repo_path.exists():
        return {"status": "missing-repo", "files": []}

    files: list[dict] = []
    if obj["kind"] == "soul":
        files.append(
            {
                "path": repo_path.name,
                "status": file_status(repo_path, local_path if local_path.is_file() else None),
            }
        )
    else:
        repo_files = walk(repo_path)
        local_files = walk(local_path)
        for rel in sorted(set(repo_files) | set(local_files)):
            files.append(
                {
                    "path": rel,
                    "status": file_status(repo_files.get(rel), local_files.get(rel)),
                }
            )

    order = ["content-diff", "missing-local", "extra-local", "eol-only", "identical"]
    present = {f["status"] for f in files}
    status = next((s for s in order if s in present), "identical")
    return {"status": status, "files": files}


# ---------------------------------------------------------------- раскладка


def parse_frontmatter(text: str) -> dict:
    """Мини-парсер frontmatter: без PyYAML, только плоские поля."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out: dict[str, str] = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if len(val) > 1 and val[0] in "\"'" and val.endswith(val[0]):
            val = val[1:-1]
        out[key] = val
    return out


def find_local_category(home: Path, name: str) -> str | None:
    """Категория установленного скилла: ищем SKILL.md в skills/*/<name>/."""
    skills_dir = home / "skills"
    if not skills_dir.is_dir():
        return None
    for cand in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        if (cand / name / "SKILL.md").is_file():
            return cand.name
    return None


def discover_objects(root: Path, home: Path) -> tuple[list[dict], list[str]]:
    """Объекты из раскладки репо agents/skills/<категория>/<имя>/.

    Возвращает (objects, legacy): legacy — пакеты, лежащие плоско
    (agents/skills/<имя>/), для которых категория неизвестна.
    """
    objects: list[dict] = []
    legacy: list[str] = []
    skills_root = root / DEFAULT_SKILLS_REL

    if skills_root.is_dir():
        for cat_dir in sorted(p for p in skills_root.iterdir() if p.is_dir()):
            if (cat_dir / "SKILL.md").is_file():
                legacy.append(cat_dir.name)
                continue
            for skill_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
                if not (skill_dir / "SKILL.md").is_file():
                    continue
                category = cat_dir.name
                name = skill_dir.name
                objects.append(
                    {
                        "kind": "skill",
                        "name": name,
                        "category": category,
                        "repo_rel": "%s/%s/%s" % (DEFAULT_SKILLS_REL, category, name),
                        "repo_path": skill_dir,
                        "local_path": home / "skills" / category / name,
                    }
                )

    objects.append(
        {
            "kind": "soul",
            "name": "SOUL.md",
            "category": "",
            "repo_rel": DEFAULT_SOUL_REPO_REL,
            "repo_path": root / DEFAULT_SOUL_REPO_REL,
            "local_path": home / DEFAULT_SOUL_LOCAL_REL,
        }
    )
    return objects, legacy


def require_layout(legacy: list[str], root: Path) -> None:
    if not legacy:
        return
    raise SyncError(
        "repo layout is flat for: %s\n"
        "Expected %s/<category>/<name>/SKILL.md.\n"
        "Fix: run 'restructure' (it moves packages and fixes %s / %s links)." % (
            ", ".join(legacy),
            DEFAULT_SKILLS_REL,
            INDEX_REL,
            CONTRIBUTING_REL,
        )
    )


# ---------------------------------------------------------------- вывод


def print_status(report: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return

    print("== prompts-kb-sync status ==")
    print("repo   : %s @ %s (%s)" % (report["repo"], report["base"], report["sha"][:12]))
    print("home   : %s" % report["home"])
    print("layout : %s/<category>/<name>/" % DEFAULT_SKILLS_REL)
    print("")
    for obj in report["objects"]:
        head = "[%s] %s" % (obj["kind"], obj["name"])
        if obj["category"]:
            head += " -> %s" % obj["category"]
        print("%s : %s" % (head, obj["status"]))
        for f in obj["files"]:
            if f["status"] != "identical":
                print("    %-14s %s" % (f["status"], f["path"]))
    print("")
    print("summary: " + ", ".join("%s=%d" % kv for kv in report["summary"].items()))
    print_ahead_warning(report.get("branches_ahead", []), report["base"])


def build_report(args, home: Path, workdir: Path) -> tuple[dict, Path, list[dict]]:
    repo_dir = ensure_clone(workdir, args.repo)
    snap, sha = make_snapshot(repo_dir, workdir, "origin/%s" % args.base)
    objects, legacy = discover_objects(snap, home)
    require_layout(legacy, snap)

    out_objects = []
    summary = {
        "identical": 0,
        "eol-only": 0,
        "content-diff": 0,
        "missing-local": 0,
        "missing-repo": 0,
        "extra-local": 0,
    }
    for obj in objects:
        res = compare_object(obj)
        summary[res["status"]] = summary.get(res["status"], 0) + 1
        out_objects.append(
            {
                "kind": obj["kind"],
                "name": obj["name"],
                "category": obj["category"],
                "repo_path": obj["repo_rel"],
                "local_path": str(obj["local_path"]),
                "status": res["status"],
                "files": res["files"],
            }
        )

    report = {
        "repo": args.repo,
        "base": args.base,
        "sha": sha,
        "home": str(home),
        "objects": out_objects,
        "summary": summary,
        "branches_ahead": ahead_branches(repo_dir, args.base),
    }
    return report, snap, objects


# ---------------------------------------------------------------- режимы


def cmd_status(args) -> int:
    home = Path(args.home).expanduser() if args.home else hermes_home()
    workdir = Path(args.workdir).expanduser() if args.workdir else default_workdir(home)
    report, _, _ = build_report(args, home, workdir)
    print_status(report, args.json)
    return 0


def cmd_diff(args) -> int:
    home = Path(args.home).expanduser() if args.home else hermes_home()
    workdir = Path(args.workdir).expanduser() if args.workdir else default_workdir(home)
    report, _, objects = build_report(args, home, workdir)
    print_ahead_warning(report.get("branches_ahead", []), report["base"])

    if args.item == "soul":
        selected = [o for o in objects if o["kind"] == "soul"]
    elif args.item.startswith("skill:"):
        spec = args.item.split(":", 1)[1]
        if "/" in spec:
            category, name = spec.split("/", 1)
            selected = [
                o
                for o in objects
                if o["kind"] == "skill" and o["name"] == name and o["category"] == category
            ]
        else:
            selected = [o for o in objects if o["kind"] == "skill" and o["name"] == spec]
            if len(selected) > 1:
                raise SyncError(
                    "ambiguous skill '%s'; use 'skill:<category>/<name>'" % spec
                )
    else:
        raise SyncError("unknown --item '%s' (use 'soul' or 'skill:<name>')" % args.item)
    if not selected:
        raise SyncError("item '%s' is not present in the repo" % args.item)

    obj = selected[0]
    res = compare_object(obj)
    shown = 0
    for f in res["files"]:
        if f["status"] != "content-diff":
            continue
        rel = f["path"]
        repo_file = obj["repo_path"] / rel if obj["kind"] == "skill" else obj["repo_path"]
        local_file = obj["local_path"] / rel if obj["kind"] == "skill" else obj["local_path"]
        raw_repo = normalize(repo_file.read_bytes())
        raw_local = normalize(local_file.read_bytes())
        if is_binary(raw_repo) or is_binary(raw_local):
            print("--- %s: binary files differ" % rel)
            shown += 1
            continue
        a = raw_repo.decode("utf-8", "replace").splitlines(keepends=True)
        b = raw_local.decode("utf-8", "replace").splitlines(keepends=True)
        # Заголовки даёт сам unified_diff: печатать свои значило бы дублировать их.
        repo_label = obj["repo_rel"] + ("/" + rel if obj["kind"] == "skill" else "")
        sys.stdout.writelines(
            difflib.unified_diff(
                a, b, fromfile="repo:" + repo_label, tofile="local:" + str(local_file), n=args.context
            )
        )
        shown += 1
    if not shown:
        print("no content differences for %s" % args.item)
    return 0


def backup_object(obj: dict, backup_root: Path, home: Path) -> None:
    local = obj["local_path"]
    if not local.exists():
        return
    dest = backup_root / local.relative_to(home)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if local.is_dir():
        shutil.copytree(local, dest, dirs_exist_ok=True)
    else:
        shutil.copy2(local, dest)


def cmd_pull(args) -> int:
    home = Path(args.home).expanduser() if args.home else hermes_home()
    workdir = Path(args.workdir).expanduser() if args.workdir else default_workdir(home)
    report, _, objects = build_report(args, home, workdir)
    print_ahead_warning(report.get("branches_ahead", []), report["base"])

    plan: list[tuple[str, dict, str]] = []
    for obj in objects:
        res = compare_object(obj)
        if res["status"] == "missing-repo":
            print("SKIP %s: not present in repo" % obj["name"])
            continue
        for f in res["files"]:
            if f["status"] in ("missing-local", "eol-only", "content-diff"):
                plan.append(("write", obj, f["path"]))
            elif f["status"] == "extra-local":
                plan.append(("delete", obj, f["path"]))

    writes = [p for p in plan if p[0] == "write"]
    deletes = [p for p in plan if p[0] == "delete"]

    print("== pull plan ==")
    for action, obj, rel in plan:
        label = obj["name"] if obj["kind"] == "soul" else "%s/%s" % (obj["category"], obj["name"])
        print("  %-6s %s :: %s" % (action, label, rel))
    print("writes=%d deletes=%d" % (len(writes), len(deletes)))

    if deletes and not args.prune:
        print("NOTE: %d extra-local file(s) kept; pass --prune to delete them" % len(deletes))
    if not args.apply:
        print("dry-run: nothing written. Re-run with --apply after confirmation.")
        return 0
    if not plan:
        print("nothing to do")
        return 0

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = home / "backups" / "prompts-kb-sync" / stamp
    for obj in objects:
        backup_object(obj, backup_root, home)
    print("backup: %s" % backup_root)

    for action, obj, rel in plan:
        if action == "delete":
            if not args.prune:
                continue
            target = obj["local_path"] / rel
            if target.is_file():
                target.unlink()
            continue
        src = obj["repo_path"] / rel if obj["kind"] == "skill" else obj["repo_path"]
        dst = obj["local_path"] / rel if obj["kind"] == "skill" else obj["local_path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())

    print("applied: %d written, %d deleted" % (len(writes), len(deletes) if args.prune else 0))

    if args.refresh_prompts:
        hermes_bin = shutil.which("hermes")
        if not hermes_bin:
            print("WARNING: 'hermes' not on PATH; run 'hermes sessions refresh-prompts' manually")
        else:
            proc = subprocess.run(
                [hermes_bin, "sessions", "refresh-prompts"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            print("refresh-prompts rc=%d" % proc.returncode)
            out = (proc.stdout or "").strip()
            if out:
                print(out)
            err = (proc.stderr or "").strip()
            if err:
                print(err)
    else:
        print("NOTE: run 'hermes sessions refresh-prompts' to apply SOUL.md to live sessions")
    return 0


# ---------------------------------------------------------------- ветки и PR


def prepare_branch(workdir: Path, repo: str, base: str, branch: str) -> Path:
    """Чистая ветка от origin/base в отдельном клоне."""
    export_dir = workdir / "export"
    if not (export_dir / ".git").exists():
        run_git(["clone", repo_url(repo), str(export_dir)], workdir)
    run_git(["fetch", "origin", "--prune"], export_dir)
    run_git(["checkout", "-B", branch, "origin/%s" % base], export_dir)
    run_git(["reset", "--hard", "origin/%s" % base], export_dir)
    run_git(["clean", "-fd"], export_dir)
    return export_dir


def remote_branch_exists(repo_dir: Path, branch: str) -> bool:
    out = run_git(["ls-remote", "--heads", "origin", branch], repo_dir).stdout
    return bool(out.strip())


def github_token() -> str:
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        value = os.environ.get(key)
        if value:
            return value.strip()
    proc = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    for line in (proc.stdout or "").splitlines():
        if line.startswith("password="):
            return line[len("password="):]
    raise SyncError(
        "no GitHub token: set GITHUB_TOKEN/GH_TOKEN or log in via Git Credential Manager"
    )


def gh_api(method: str, url: str, token: str, payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer %s" % token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "prompts-kb-sync")
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
        return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise SyncError("GitHub API %s %s failed: HTTP %d %s" % (method, url, exc.code, detail)) from exc
    except urllib.error.URLError as exc:
        raise SyncError("GitHub API %s %s failed: %s" % (method, url, exc.reason)) from exc


def commit_and_finish(
    args,
    export_dir: Path,
    workdir: Path,
    branch: str,
    touched: list[str],
    message: str,
    pr_title: str,
    pr_body: str,
) -> int:
    # Дерево подготовлено reset --hard + clean -fd, поэтому любое отличие от HEAD
    # принадлежит нам. Индексируем всё дерево: git mv уже ставит переименование
    # в индекс, и точечный `git add -A -- <старый путь>` падает на несуществующем
    # pathspec.
    status = run_git(["status", "--porcelain"], export_dir).stdout.strip()
    if not status:
        print("nothing to do: no changes")
        return 0

    run_git(["add", "-A"], export_dir)
    status = run_git(["status", "--porcelain"], export_dir).stdout.strip()
    if not status:
        print("nothing to do: no staged changes")
        return 0
    print(status)
    print("")

    msg_file = workdir / "commit-message.txt"
    msg_file.write_text(message, encoding="utf-8", newline="\n")
    run_git(["commit", "-F", str(msg_file)], export_dir)
    head = run_git(["rev-parse", "--short", "HEAD"], export_dir).stdout.strip()
    print("committed %s on %s" % (head, branch))

    if not args.push:
        print("no push: re-run with --push after confirmation")
        return 0

    run_git(["push", "-u", "origin", branch], export_dir)
    print("pushed %s" % branch)

    token = github_token()
    owner = args.repo.split("/", 1)[0]
    url = "https://api.github.com/repos/%s/pulls" % args.repo
    try:
        pr = gh_api(
            "POST",
            url,
            token,
            {"title": pr_title, "head": branch, "base": args.base, "body": pr_body},
        )
        print("PR #%s state=%s url=%s" % (pr.get("number"), pr.get("state"), pr.get("html_url")))
    except SyncError as exc:
        if "422" not in str(exc):
            raise
        existing = gh_api(
            "GET", "%s?head=%s:%s&state=all&per_page=5" % (url, owner, branch), token
        )
        if not existing:
            raise
        pr = existing[0]
        print(
            "PR already exists: #%s state=%s url=%s"
            % (pr.get("number"), pr.get("state"), pr.get("html_url"))
        )
    return 0


# ---------------------------------------------------------------- restructure


def fix_repo_links(export_dir: Path, name: str, category: str, notes: list[str]) -> list[str]:
    """Переписывает ссылки agents/skills/<имя> -> agents/skills/<категория>/<имя>."""
    touched: list[str] = []
    pattern = re.compile(
        r"%s/%s(?![\w.-])" % (re.escape(DEFAULT_SKILLS_REL), re.escape(name))
    )
    replacement = "%s/%s/%s" % (DEFAULT_SKILLS_REL, category, name)

    for rel in (INDEX_REL, CONTRIBUTING_REL):
        path = export_dir / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        new_text, count = pattern.subn(replacement, text)
        if count:
            path.write_text(new_text, encoding="utf-8", newline="\n")
            touched.append(path.as_posix())
            notes.append("%s: %d link(s) rewritten for %s" % (rel, count, name))

    contributing = export_dir / CONTRIBUTING_REL
    if contributing.is_file():
        text = contributing.read_text(encoding="utf-8")
        old = "%s/<имя-скилла>/" % DEFAULT_SKILLS_REL
        new = "%s/<категория>/<имя-скилла>/" % DEFAULT_SKILLS_REL
        if old in text:
            contributing.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
            touched.append(contributing.as_posix())
            notes.append("%s: placeholder path updated" % CONTRIBUTING_REL)
    return touched


def cmd_restructure(args) -> int:
    home = Path(args.home).expanduser() if args.home else hermes_home()
    workdir = Path(args.workdir).expanduser() if args.workdir else default_workdir(home)
    repo_dir = ensure_clone(workdir, args.repo)

    branch = args.branch or ("refactor_ai/skills-layout-%s" % datetime.now().strftime("%Y%m%d"))
    if remote_branch_exists(repo_dir, branch):
        raise SyncError("branch '%s' already exists on origin; pick another with --branch" % branch)

    export_dir = prepare_branch(workdir, args.repo, args.base, branch)
    _, legacy = discover_objects(export_dir, home)
    if not legacy:
        print("nothing to restructure: layout already is %s/<category>/<name>/" % DEFAULT_SKILLS_REL)
        return 0

    overrides: dict[str, str] = {}
    for spec in args.category or []:
        if "=" not in spec:
            raise SyncError("--category expects '<name>=<category>', got '%s'" % spec)
        name, category = spec.split("=", 1)
        overrides[name.strip()] = category.strip()

    plan: list[tuple[str, str]] = []
    unknown: list[str] = []
    for name in legacy:
        category = overrides.get(name) or find_local_category(home, name)
        if not category:
            unknown.append(name)
            continue
        plan.append((name, category))
    if unknown:
        raise SyncError(
            "cannot detect category for: %s\n"
            "Pass --category '<name>=<category>' for each, or install the skill locally first."
            % ", ".join(unknown)
        )

    notes: list[str] = []
    touched: list[str] = []
    print("== restructure plan ==")
    print("branch : %s (base %s)" % (branch, args.base))
    for name, category in plan:
        src = export_dir / DEFAULT_SKILLS_REL / name
        dst = export_dir / DEFAULT_SKILLS_REL / category / name
        print("  move %s/%s -> %s/%s/%s" % (DEFAULT_SKILLS_REL, name, DEFAULT_SKILLS_REL, category, name))
        dst.parent.mkdir(parents=True, exist_ok=True)
        run_git(["mv", str(src.relative_to(export_dir)), str(dst.relative_to(export_dir))], export_dir)
        touched.append(src.as_posix())
        touched.append(dst.as_posix())
        touched.extend(fix_repo_links(export_dir, name, category, notes))

    for n in notes:
        print("note   : %s" % n)
    print("")

    message = args.message or (
        RESTRUCTURE_SUBJECT
        + "\n\n"
        + "Раскладывает пакеты скиллов по категориям, зеркаля структуру ~/.hermes/skills.\n"
        + "Категория теперь берётся из пути, отдельный файл-маппинг не нужен.\n"
        + "Перемещено: %s.\n" % ", ".join("%s -> %s" % (n, c) for n, c in plan)
    )
    body = (
        "Раскладка скиллов приведена к виду `%s/<категория>/<имя>/`, "
        "как в `~/.hermes/skills`.\n\n"
        "Перемещено: %s.\n\n"
        "Категория берётся из пути, файл-маппинг больше не нужен.\n\n"
        "Не мержить без ревью владельца.\n"
        % (DEFAULT_SKILLS_REL, ", ".join("%s -> %s" % (n, c) for n, c in plan))
    )
    return commit_and_finish(
        args,
        export_dir,
        workdir,
        branch,
        touched,
        message,
        args.pr_title or RESTRUCTURE_SUBJECT,
        body,
    )


# ---------------------------------------------------------------- экспорт


def compose_files(files: list[str]) -> str:
    root = sorted(f for f in files if "/" not in f)
    groups: dict[str, list[str]] = {}
    for f in files:
        if "/" in f:
            head, tail = f.split("/", 1)
            groups.setdefault(head, []).append(tail)
    parts = ["`%s`" % r for r in root]
    for head in sorted(groups):
        parts.append("`%s/{%s}`" % (head, ",".join(sorted(groups[head]))))
    return ", ".join(parts) + " (итого %d файлов)" % len(files)


def index_entry(name: str, category: str, version: str, description: str, files: list[str]) -> str:
    desc = description or "TODO: заполнить описание перед merge."
    ver = version or "unknown"
    repo_rel = "%s/%s/%s" % (DEFAULT_SKILLS_REL, category, name)
    return (
        "### `%s/%s/` — v%s\n"
        "- **Описание:** %s\n"
        "- **Состав:** %s\n"
        "- **Файл:** [`%s/SKILL.md`](%s/SKILL.md)\n"
        "- **Примечание:** выгружено из локальной установки Hermes; проверь описание "
        "и требования перед merge. Ожидаемый путь установки: "
        "`~/.hermes/skills/%s/%s/`.\n"
        "- **Оригинал файла:** локальная установка Hermes `%s/%s`, v%s; "
        "переводы строк нормализованы в LF.\n"
        % (
            category,
            name,
            ver,
            desc,
            compose_files(files),
            repo_rel,
            repo_rel,
            category,
            name,
            category,
            name,
            ver,
        )
    )


def update_index(index_path: Path, entry: str) -> list[str]:
    """Вставка записи в раздел скиллов + счётчики. Возвращает список замечаний."""
    notes: list[str] = []
    text = index_path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)

    start = next((i for i, l in enumerate(lines) if l.strip() == INDEX_SKILLS_HEADING), None)
    if start is None:
        notes.append("INDEX.md: heading '%s' not found; entry appended at EOF" % INDEX_SKILLS_HEADING)
        lines.append("\n" + entry + "\n")
    else:
        end = len(lines)
        for i in range(start + 1, len(lines)):
            if lines[i].startswith("## "):
                end = i
                break
        # Пустая строка после записи: иначе следующий заголовок прилипает к списку.
        lines[end:end] = ["\n" + entry, "\n"]

    text = "".join(lines)
    counter = re.compile(
        r"(Всего записей:\s*)(\d+)(\s*\(из них промптов:\s*\d+,\s*скилл-пакетов:\s*)(\d+)(\s*,)",
        re.UNICODE,
    )

    def bump(m):
        return "%s%d%s%d%s" % (m.group(1), int(m.group(2)) + 1, m.group(3), int(m.group(4)) + 1, m.group(5))

    new_text, n = counter.subn(bump, text, count=1)
    if n == 0:
        notes.append("INDEX.md: counters line not recognized; update totals manually")
    index_path.write_text(new_text, encoding="utf-8", newline="\n")
    return notes


def copy_tree_normalized(src: Path, dst: Path, prune: bool, touched: list[str], notes: list[str]) -> None:
    """Зеркалирование локального пакета в репо с принудительным LF."""
    src_files = walk(src)
    dst_files = walk(dst)
    for rel, path in sorted(src_files.items()):
        data = path.read_bytes()
        if not is_binary(data):
            data = normalize(data)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        old = target.read_bytes() if target.exists() else None
        if old != data:
            target.write_bytes(data)
            touched.append((dst / rel).as_posix())
    for rel in sorted(set(dst_files) - set(src_files)):
        if prune:
            (dst / rel).unlink()
            touched.append((dst / rel).as_posix())
        else:
            notes.append("repo-only file kept (pass --prune-repo to delete): %s" % (dst / rel))


def cmd_export(args) -> int:
    home = Path(args.home).expanduser() if args.home else hermes_home()
    workdir = Path(args.workdir).expanduser() if args.workdir else default_workdir(home)
    repo_dir = ensure_clone(workdir, args.repo)
    print_ahead_warning(ahead_branches(repo_dir, args.base), args.base)

    branch = args.branch or ("chore_ai/sync-%s" % datetime.now().strftime("%Y%m%d"))
    if remote_branch_exists(repo_dir, branch):
        raise SyncError("branch '%s' already exists on origin; pick another with --branch" % branch)

    export_dir = prepare_branch(workdir, args.repo, args.base, branch)
    objects, legacy = discover_objects(export_dir, home)
    require_layout(legacy, export_dir)

    notes: list[str] = []
    touched: list[str] = []
    changed_objects: list[str] = []
    new_skills: list[str] = []

    tracked = {(o["category"], o["name"]) for o in objects if o["kind"] == "skill"}

    for obj in objects:
        if not obj["local_path"].exists():
            notes.append("skip %s: not installed locally" % obj["name"])
            continue
        before = set(touched)
        if obj["kind"] == "soul":
            data = obj["local_path"].read_bytes()
            if not is_binary(data):
                data = normalize(data)
            target = obj["repo_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            old = target.read_bytes() if target.exists() else None
            if old != data:
                target.write_bytes(data)
                touched.append(target.as_posix())
        else:
            copy_tree_normalized(
                obj["local_path"], obj["repo_path"], args.prune_repo, touched, notes
            )
        if set(touched) - before:
            changed_objects.append(
                obj["name"] if obj["kind"] == "soul" else "%s/%s" % (obj["category"], obj["name"])
            )

    for spec in args.export_skill or []:
        if "/" not in spec:
            raise SyncError("--export-skill expects '<category>/<name>', got '%s'" % spec)
        category, name = spec.split("/", 1)
        local_dir = home / "skills" / category / name
        if not (local_dir / "SKILL.md").is_file():
            raise SyncError("local skill not found: %s" % local_dir)
        if (category, name) in tracked:
            notes.append("skill '%s/%s' is already tracked; exported as tracked object" % (category, name))
            continue

        repo_skill_dir = export_dir / DEFAULT_SKILLS_REL / category / name
        copy_tree_normalized(local_dir, repo_skill_dir, args.prune_repo, touched, notes)
        files = sorted(walk(local_dir))
        fm = parse_frontmatter((local_dir / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
        index_path = export_dir / INDEX_REL
        notes.extend(
            update_index(
                index_path,
                index_entry(name, category, fm.get("version", ""), fm.get("description", ""), files),
            )
        )
        touched.append(index_path.as_posix())
        new_skills.append("%s/%s" % (category, name))
        changed_objects.append("%s/%s" % (category, name))

    print("== export plan ==")
    print("branch : %s (base %s)" % (branch, args.base))
    print("objects: %s" % ", ".join(sorted(set(changed_objects))) or "-")
    if new_skills:
        print("new    : %s (INDEX.md updated)" % ", ".join(new_skills))
    for n in notes:
        print("note   : %s" % n)
    print("")

    message = args.message or (
        COMMIT_SUBJECT
        + "\n\n"
        + "Переносит установленные в Hermes пакеты скиллов и SOUL.md в базу знаний.\n"
        + "Переводы строк нормализованы в LF согласно .gitattributes.\n"
        + "Объекты: %s.\n" % ", ".join(sorted(set(changed_objects)))
    )
    body = (
        "Синхронизация установленных в Hermes версий с базой знаний.\n\n"
        "Объекты: %s.\n\n"
        "Переводы строк нормализованы в LF согласно `.gitattributes`.\n\n"
        "Не мержить без ревью владельца.\n" % ", ".join(sorted(set(changed_objects)))
    )
    return commit_and_finish(
        args, export_dir, workdir, branch, touched, message, args.pr_title or COMMIT_SUBJECT, body
    )


def cmd_verify(args) -> int:
    home = Path(args.home).expanduser() if args.home else hermes_home()
    workdir = Path(args.workdir).expanduser() if args.workdir else default_workdir(home)
    repo_dir = ensure_clone(workdir, args.repo)

    main_sha = run_git(["ls-remote", "--heads", "origin", args.base], repo_dir).stdout.split()
    print("%s: %s" % (args.base, main_sha[0][:12] if main_sha else "not found"))

    exists = remote_branch_exists(repo_dir, args.branch)
    print("branch %s on origin: %s" % (args.branch, "yes" if exists else "no"))

    token = github_token()
    owner = args.repo.split("/", 1)[0]
    pulls = gh_api(
        "GET",
        "https://api.github.com/repos/%s/pulls?head=%s:%s&state=all&per_page=5"
        % (args.repo, owner, args.branch),
        token,
    )
    if not pulls:
        print("PR: none")
        return 0
    for pr in pulls:
        print("PR #%s state=%s url=%s" % (pr.get("number"), pr.get("state"), pr.get("html_url")))
    return 0


# ---------------------------------------------------------------- CLI


def add_common_options(p: argparse.ArgumentParser, suppress: bool = False) -> None:
    """Общие опции.

    В субпарсерах дефолты подавляются (SUPPRESS), иначе argparse затирает
    значение, переданное ДО имени субкоманды, своим дефолтом.
    """
    def default(value):
        return argparse.SUPPRESS if suppress else value

    # В подавленном варианте подстановка %(default)s недопустима: argparse
    # пытается раскрыть её и падает с KeyError, так как дефолта нет.
    repo_help = "owner/repo, URL or local path" if suppress else "owner/repo, URL or local path (default: %(default)s)"
    base_help = "base branch" if suppress else "base branch (default: %(default)s)"
    p.add_argument("--repo", default=default(DEFAULT_REPO), help=repo_help)
    p.add_argument("--base", default=default(DEFAULT_BASE), help=base_help)
    p.add_argument("--home", default=default(None), help="override HERMES_HOME")
    p.add_argument("--workdir", default=default(None), help="override working directory for clones")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pkb_sync.py", description="prompts-kb sync helper")
    add_common_options(p, suppress=False)

    sub = p.add_subparsers(dest="mode", required=True)

    s = sub.add_parser("status", help="compare installed files with repo base branch")
    add_common_options(s, suppress=True)
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("diff", help="show unified diff for one object")
    add_common_options(s, suppress=True)
    s.add_argument("--item", required=True, help="'soul', 'skill:<name>' or 'skill:<category>/<name>'")
    s.add_argument("--context", type=int, default=3)
    s.set_defaults(func=cmd_diff)

    s = sub.add_parser("restructure", help="move flat packages into <category>/<name> on a new branch")
    add_common_options(s, suppress=True)
    s.add_argument("--branch", help="new branch name (default: refactor_ai/skills-layout-<YYYYMMDD>)")
    s.add_argument("--category", action="append", help="'<name>=<category>' when it cannot be detected")
    s.add_argument("--message", help="override commit message")
    s.add_argument("--pr-title", help="override PR title")
    s.add_argument("--push", action="store_true", help="push branch and open a PR")
    s.set_defaults(func=cmd_restructure)

    s = sub.add_parser("pull", help="install repo versions locally (dry-run by default)")
    add_common_options(s, suppress=True)
    s.add_argument("--apply", action="store_true", help="actually write files")
    s.add_argument("--prune", action="store_true", help="delete extra-local files")
    s.add_argument("--refresh-prompts", action="store_true", help="run hermes sessions refresh-prompts")
    s.set_defaults(func=cmd_pull)

    s = sub.add_parser("export", help="commit local versions to a new branch (no push by default)")
    add_common_options(s, suppress=True)
    s.add_argument("--branch", help="new branch name (default: chore_ai/sync-<YYYYMMDD>)")
    s.add_argument("--export-skill", action="append", help="extra local skill '<category>/<name>' (repeatable)")
    s.add_argument("--prune-repo", action="store_true", help="delete repo files missing locally")
    s.add_argument("--message", help="override commit message")
    s.add_argument("--pr-title", help="override PR title")
    s.add_argument("--push", action="store_true", help="push branch and open a PR")
    s.set_defaults(func=cmd_export)

    s = sub.add_parser("verify", help="check remote branch and PR state")
    add_common_options(s, suppress=True)
    s.add_argument("--branch", required=True)
    s.set_defaults(func=cmd_verify)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SyncError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
