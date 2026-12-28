---
name: prompts-kb-sync
description: Sync Hermes skills and SOUL.md with a prompts-kb repo.
version: 0.3.0
author: Roman Bugaev (Hermes-Bugaev-RV), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, soul, git, github, sync, knowledge-base]
    related_skills: [hermes-agent-skill-authoring]
---

# Синхронизация скиллов и SOUL.md с prompts-kb

Двусторонняя синхронизация установленных в Hermes пакетов скиллов и `SOUL.md` с базой знаний
`github.com/Hermes-Bugaev-RV/prompts-kb`. Раскладка репо **зеркалит Hermes**:
`agents/skills/<категория>/<имя>/` — поэтому категория берётся из пути, отдельный файл-маппинг
не нужен. Всю работу делает `scripts/pkb_sync.py`: клонирует репо, сравнивает файлы с нормализацией
переводов строк, ставит пакеты **копированием** (без `hermes skills install`, чтобы не попадать в
hub-lock и не терять локальные правки при `hermes skills update`), а обратную выгрузку оформляет
веткой и PR.

Скрипт никогда не коммитит в `main` и никогда не мержит PR — только ветка + PR.

## When to Use

- Нужно получить актуальные версии скиллов и `SOUL.md` из базы знаний и поставить их в Hermes.
- Нужно узнать, чем установленная версия отличается от `main` (включая чисто CRLF/LF-расхождения).
- Нужно выгрузить локальные версии обратно в репозиторий веткой и PR.
- Репо ещё плоский (`agents/skills/<имя>/`) — нужен переезд на раскладку по категориям.
- Не используй для: правки промптов в тематических папках, установки скиллов из публичных
  каталогов (`hermes skills install`), синхронизации `USER.md` (в базе не хранится).

## Prerequisites

- `git` в PATH и доступ на чтение репо.
- `python3` 3.10+ — только стандартная библиотека (PyYAML не нужен).
- Для `export --push` / `restructure --push` / `verify`: push-доступ. Токен берётся из
  `GITHUB_TOKEN`/`GH_TOKEN`, иначе из Git Credential Manager (`git credential fill`).
  Токен никогда не печатается.
- Раскладка репо: `agents/skills/<категория>/<имя>/SKILL.md`. Если пакеты лежат плоско,
  `status`/`pull`/`export` остановятся с понятной ошибкой — сначала `restructure`.

## How to Run

Все вызовы — через `terminal`, скрипт лежит рядом со скиллом:

```bash
python3 "$HERMES_HOME/skills/autonomous-ai-agents/prompts-kb-sync/scripts/pkb_sync.py" status
```

## Quick Reference

| Задача | Команда |
|---|---|
| Сравнить установленное с `main` | `pkb_sync.py status [--json]` |
| Diff одного объекта | `pkb_sync.py diff --item soul` / `--item skill:<кат>/<имя>` |
| Переехать на раскладку по категориям | `pkb_sync.py restructure [--category <имя>=<кат>]` |
| План установки (ничего не пишет) | `pkb_sync.py pull` |
| Установить/обновить локально | `pkb_sync.py pull --apply [--prune] [--refresh-prompts]` |
| Подготовить ветку и коммит (без пуша) | `pkb_sync.py export [--export-skill <кат>/<имя>]` |
| Добавить в репо новый пакет, которого там нет | `pkb_sync.py export --export-skill <кат>/<имя> [--message …]` |
| Запушить ветку и открыть PR | `pkb_sync.py export --push` |
| Проверить ветку и PR | `pkb_sync.py verify --branch <ветка>` |

`status` / `pull` / `export` сравнивают с `origin/<base>` (по умолчанию `main`) и печатают
`WARNING: branch(es) ahead of origin/<base>` для веток, где есть ещё не влитые коммиты.

## Procedure

1. **Сверь состояние.** Запусти `status`. Критерий: по каждому объекту виден один из статусов
   `identical` / `eol-only` / `content-diff` / `missing-local` / `missing-repo` / `extra-local`.
   `eol-only` — не расхождение содержимого. Если ошибка про плоскую раскладку — шаг 1a.
   Если в `origin` есть ветки с коммитами впереди `main`, скрипт печатает
   `WARNING: branch(es) ahead of origin/main: <ветка> (+N)` — это незамерженный PR: его пакеты
   в сравнение не попадут, пока он не влит (посмотреть их можно через `--base <ветка>`).
   1a. **Переезд раскладки.** `restructure` (без `--push`) переносит пакеты в
      `agents/skills/<категория>/<имя>/` через `git mv` (история сохраняется), правит ссылки в
      `INDEX.md` и плейсхолдер в `CONTRIBUTING.md`. Категория берётся из локальной установки;
      если скилл локально не стоит — передай `--category <имя>=<кат>`. Критерий: коммит на ветке
      `refactor_ai/skills-layout-<дата>`, повторный `restructure` отвечает
      «nothing to restructure».
2. **Покажи расхождения.** Для каждого `content-diff` выведи `diff --item ...`. Критерий:
   пользователь видит конкретные строки, а не только имена файлов.
3. **Спроси перед записью.** Любой `pull --apply`, `export --push`, `restructure --push` — только
   после явного согласия (`clarify`). Критерий: получено подтверждение, а не «делай».
4. **Установи из репо.** `pull --apply`. Скрипт делает бэкап в
   `$HERMES_HOME/backups/prompts-kb-sync/<timestamp>/` и пишет файлы с LF. Критерий: повторный
   `status` показывает `identical` по всем объектам.
5. **Обнови SOUL.md в рантайме.** Файла на диске недостаточно: промпт сессии хранится в
   `state.db` и пересобирается только по запросу. Выполни `pull --apply --refresh-prompts`
   (или `hermes sessions refresh-prompts`). Критерий: команда отработала без ошибок.
6. **Выгрузи локальное в репо.** `export` без `--push` создаёт ветку `chore_ai/sync-<YYYYMMDD>` и
   коммит в отдельном клоне `$HERMES_HOME/cache/prompts-kb-sync/export` (клон `…/repo` остаётся на
   `main` и для проверки коммита не годится). Критерий: `git show --stat HEAD` в `export`
   показывает только ожидаемые файлы; `git show HEAD:<путь> | sha256sum` совпадает с
   `tr -d '\r' < <локальный файл> | sha256sum`; мусор вроде `__pycache__` не попал; новый скилл
   получил запись в `INDEX.md` с путём `agents/skills/<категория>/<имя>/`.
   6a. **Новый пакет, которого в репо ещё нет.** `status`/`export` перечисляют пакеты по снимку
      `origin/<base>`, а не по `$HERMES_HOME/skills`: неотслеживаемый локальный скилл не виден
      даже как `extra-local`, и `export` без явного имени для него ничего не делает. Передай
      `export --export-skill <категория>/<имя>` (категория — как в локальной установке
      `$HERMES_HOME/skills/<категория>/<имя>`). Критерий: в плане есть строка
      `new : <кат>/<имя> (INDEX.md updated)`. Свой пакет `prompts-kb-sync` добавляется в репо
      только так.
   6b. **Сообщение коммита.** Дефолтный subject у `export` — общий (`chore(kb): синхронизирует
      скиллы и SOUL.md…`); для нового пакета или содержательной правки передай `--message`
      (и `--pr-title` для PR) в формате `type(scope): <русский subject>`. Многострочный
      `--message` на Windows надёжнее передавать не через bash-строку, а списком argv из Python
      (`subprocess.run([sys.executable, script, "export", "--message", msg])`).
7. **Пуш и PR — после подтверждения.** `export --push`. Критерий: `verify --branch <ветка>` печатает
   номер PR, `state=open` и URL. Не мержи — это делает владелец репо.

## Pitfalls

- **Ложные расхождения из-за EOL.** В репо принудительный LF (`.gitattributes`), локально файлы
  могут лежать в CRLF. Скрипт сравнивает нормализованные байты и помечает такое как `eol-only`.
  Не считай это поводом для PR.
- **Версия в frontmatter не показатель.** `version:` может совпадать при разном содержимом
  (в `building-uvm-block-env` v0.7.7 локально продублирован хвост первого абзаца). Сравнение только
  побайтовое.
- **Запись файла ≠ применение промпта.** `SOUL.md` читается при сборке системного промпта; тёплая
  сессия держит сохранённый промпт до `hermes sessions refresh-prompts` или `/new`.
- **Новый скилл не виден в текущей сессии.** Индекс скиллов кэшируется при старте сессии —
  `skills_list` увидит пакет только в новой сессии. Это ожидаемо.
- **Неотслеживаемый локальный скилл не виден ни `status`, ни `export`.** `discover_objects` идёт
  по снимку репо, поэтому пакет, которого нет в `origin/<base>`, не попадает ни в `missing-repo`,
  ни в `extra-local`. «status чистый» ≠ «все локальные пакеты в базе»; добавлять — только
  `export --export-skill <кат>/<имя>`, иначе `export` молча ответит `nothing to do`.
- **Ветка `export` живёт не в `.../repo`.** Клон `$HERMES_HOME/cache/prompts-kb-sync/repo`
  остаётся на `main` (и может отставать от origin); ветку и коммит `export` смотреть, диффить и
  пушить нужно в `$HERMES_HOME/cache/prompts-kb-sync/export`. Пока пакета нет в `origin/<base>`,
  `status` его не покажет — это не баг.
- **`INDEX.md` после `export` — генерированный текст.** Описание берётся дословно из frontmatter
  (у скиллов Hermes — короткое английское), счётчики правятся регуляркой под формат
  «Всего записей: N (из них промптов: P, скилл-пакетов: S, …)», а перед вставленной записью
  появляется лишняя пустая строка. Это косметика: описание перед merge можно переписать
  по-русски вручную, а счётчики — проверить глазами, если формат строки менялся.
- **Копирование вместо `hermes skills install`.** Сознательно: hub-установка регистрирует пакет в
  `.hub/lock.json`, и `hermes skills update` может затереть локальные правки. Зато нет карантина и
  скана — репо твой, это осознанный размен.
- **Лишние файлы в пакете.** `pull` не удаляет локальные файлы, которых нет в репо, — только
  сообщает `extra-local`. Удаление — явным `--prune`.
- **Пуш в существующую ветку.** Если ветка уже есть на origin, `export`/`restructure` остановятся —
  выбери другое имя через `--branch`, чтобы не дописывать в чужой PR.
- **Пути.** Аргументы `--home` / `--workdir` / `--repo` — нативные (`C:/Users/...`): нативный Python
  видит MSYS-путь `/tmp` как `C:\tmp`. Поймано на практике.
- **`--repo` как локальный путь.** Принимается для зеркал и отладки: `status`/`pull`/`export`
  работают против локального клона и его веток (`--base <ветка>`).
- **Категория — часть ключа пакета.** Если пакет в репо лежит в `verification/<имя>`, а локально в
  `testing/<имя>`, `status` покажет `missing-local` (не `content-diff`), `diff --item` его не найдёт, а
  `pull --apply` создаст вторую копию в категории репо. Перед сверкой убедись, что категории
  совпадают (`find $HERMES_HOME/skills -name SKILL.md`), иначе сверяй пакет вручную по имени.
- **Открытый PR — не база, но скрипт о нём предупреждает.** Сверка идёт по `origin/<base>`
  (`main`), поэтому пакеты из ещё не смерженной ветки (`chore_ai/sync-*` и т. п.) в сравнение не
  попадают — зато `status` / `pull` / `export` печатают
  `WARNING: branch(es) ahead of origin/main: <ветка> (+N)`, если такие ветки есть. Это сигнал
  смотреть PR до pull; сравнить с самой веткой — `--base <ветка>`
  (или `git diff --name-status main...origin/<ветка>`).

## Verification

- `status` после `pull --apply` показывает `identical` по всем объектам и осознанный список
  `extra-local`.
- Ветки `origin` с коммитами впереди `main` дают в конце вывода `WARNING: branch(es) ahead of
  origin/main: … (+N)` (и то же в поле `branches_ahead` у `status --json`); когда все ветки
  влиты — предупреждения нет.
- `restructure` на уже переехавшем репо отвечает «nothing to restructure» — повторный прогон
  безопасен.
- `export` без `--push`: в клоне `…/export` ветка с единственным коммитом, `git show --stat HEAD` —
  только ожидаемые файлы, sha256 блобов совпадает с локальными после LF-нормализации,
  `git ls-remote --heads origin` не показывает новую ветку (main не тронут).
- `verify --branch <ветка>` подтверждает: ветка есть на origin, PR открыт, URL совпадает с тем,
  что вернул `--push`.
- Бэкап существует: `ls $HERMES_HOME/backups/prompts-kb-sync/` — свежий каталог с меткой времени.
- Ни один вызов не менял `main`: `git ls-remote --heads origin main` совпадает с исходным SHA.
