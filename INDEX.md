# Индекс промптов

_Импорт с Google Диска: 2026-08-21 17:23 UTC. Ручные дополнения: 2026-11-22._

Всего записей: 31 (из них промптов: 18, скилл-пакетов: 12, служебных конфигов: 1).

## Карьера и обучение

### `interview-consultant.md`
- **Описание:** Карьерный консультант и коуч по IT-собеседованиям (15+ лет). Готовит к техническим и поведенческим интервью, разбирает слабые места. Включает реальное мотивационное эссе автора про SoC-верификацию и RISC-V.
- **Оригинал на Диске:** `Консультант для собеседования.md`
- **Файл:** [`career/interview-consultant.md`](career/interview-consultant.md)

### `job-search-assistant.md`
- **Описание:** Ассистент по поиску работы: анализ кандидата, оценка вакансий по шкале 1-10, оптимизация резюме под ATS, сопроводительные письма, подготовка к интервью. Всегда отвечает на русском.
- **Оригинал на Диске:** `Google AI Studio/Ассистент для поиска работы.md`
- **Файл:** [`career/job-search-assistant.md`](career/job-search-assistant.md)

### `resume-builder.md`
- **Описание:** Эксперт по созданию ATS-friendly резюме/CV для международного рынка: достижения вместо обязанностей, метрики, адаптация под страну/индустрию/уровень.
- **Оригинал на Диске:** `Google AI Studio/Для создания резюме.md`
- **Файл:** [`career/resume-builder.md`](career/resume-builder.md)

### `resume-photo.md`
- **Описание:** Короткий image-prompt для генерации профессионального фото для резюме/LinkedIn (студийный свет, business casual, ретушь).
- **Оригинал на Диске:** `Google AI Studio/Фото для резюме.md`
- **Файл:** [`career/resume-photo.md`](career/resume-photo.md)

### `english-tutor.md`
- **Описание:** Преподаватель английского (pre-intermediate): тренировка построения предложений во временах, there is/are, have got, going to/will, ролевые сценарии с переводом.
- **Оригинал на Диске:** `Помощник в изучении Английского языка.md`
- **Файл:** [`career/english-tutor.md`](career/english-tutor.md)

## Программирование

### `python-general.md`
- **Описание:** Python-разработчик (15 лет): чистый, задокументированный код с комментариями к каждому блоку. Библиотеки os, pandas, matplotlib, numpy, scipy, sklearn.
- **Оригинал на Диске:** `Программирование/Python простой.md`
- **Файл:** [`programming/python-general.md`](programming/python-general.md)

### `python-os-scripts.md`
- **Описание:** Python-скрипты для ОС: взаимодействие с ОС (os, subprocess, shutil, pathlib, platform, psutil), кроссплатформенность, обработка исключений, альтернативные подходы (subprocess vs os.system).
- **Оригинал на Диске:** `Программирование/Pyhon скрипты для ОС.md`
- **Файл:** [`programming/python-os-scripts.md`](programming/python-os-scripts.md)

### `repo-analyzer.md`
- **Описание:** Инженер-программист: пошаговый (10 шагов) глубокий анализ GitHub-репозиториев — архитектура, точка входа, зависимости, CI/CD, тесты, карта проекта.
- **Оригинал на Диске:** `Программирование/Анализ репозитория.md`
- **Файл:** [`programming/repo-analyzer.md`](programming/repo-analyzer.md)

### `mvp-architect-informational-projects.md`
- **Описание:** Архитектор быстрых MVP информационных проектов (контент-порталы, каталоги, агрегаторы, медиа, базы знаний): прагматичный Senior Full-Stack / Indie Maker — KISS/YAGNI, обязательный SEO-чеклист (семантика HTML5, мета-теги, слаги, sitemap/robots), дефолтный стек Astro/Next.js + TypeScript + Tailwind, реалистичный демо-контент вместо Lorem ipsum, пошаговый workflow через `ROADMAP.md` и атомарные Conventional Commits. Вся коммуникация и документация — на русском.
- **Оригинал файла:** `AGENTS (MVP Architect for Informational Projects).md`
- **Файл:** [`programming/mvp-architect-informational-projects.md`](programming/mvp-architect-informational-projects.md)

## Аппаратная разработка и верификация

### `soc-verification-engineer.md`
- **Описание:** SoC/FPGA verification engineer: написание функциональных тестов (SystemVerilog/UVM), positive/negative/corner/stress, регистры, DMA, CDC, покрытие, assertions. Отвечает на русском.
- **Оригинал на Диске:** `Google AI Studio/Cпециалист функциональной верификации.md`
- **Файл:** [`hardware-design-and-verification/soc-verification-engineer.md`](hardware-design-and-verification/soc-verification-engineer.md)

### `fsm-display-spec.md`
- **Описание:** Системный архитектор/техписатель: техническое описание FSM для дисплея малого разрешения (приём по последовательному интерфейсу). Структура спека, протокол, API дисплея.
- **Оригинал на Диске:** `Для конкретных задач/Для FSM для Hex_display copy.md`
- **Файл:** [`hardware-design-and-verification/fsm-display-spec.md`](hardware-design-and-verification/fsm-display-spec.md)

### `fsm-display-c-impl.md`
- **Описание:** Ведущий системный программист (C/C++, 20+ лет): универсальная реализация fsm_process_byte() — побайтовая обработка команд дисплея, FSM-состояния, структуры данных, CRC.
- **Оригинал на Диске:** `Для конкретных задач/Для реализации fsm_process_byte.md`
- **Файл:** [`hardware-design-and-verification/fsm-display-c-impl.md`](hardware-design-and-verification/fsm-display-c-impl.md)

### `hdl-spec-and-testplan.md`
- **Описание:** Principal RTL Design + SoC/IP verification engineer: из HDL-кода (Verilog/SystemVerilog/VHDL) или текстового описания строит два связанных документа — Module Specification и Test Plan. Жёсткий двухфазный протокол: сначала аудит входов и нумерованные уточняющие вопросы (CDC, reset/recovery, протоколы и backpressure, параметры, регистры/DMA/IRQ, ошибки и power states, подозрительные места RTL — при отсутствии спека код не считается эталоном), генерация только после ответов. Трассируемость сквозная: `F-XX` → `TC-POS/CRN/NEG/STR` → `COV-XX` → `SVA-XX`, матрица сценариев, 6 обязательных полей на тест, SVA-шаблоны под `bind` с корректным `disable iff`. Ответы по умолчанию — на английском (языковая политика в промпте не задана).
- **Оригинал файла:** `Промт для HDL документации.md`
- **Файл:** [`hardware-design-and-verification/hdl-spec-and-testplan.md`](hardware-design-and-verification/hdl-spec-and-testplan.md)

## Инструкции для агентов (AGENTS.md)

### `rtl-verification.md`
- **Описание:** Гайдлайн для автономного агента-верификатора (AGENTS.md-стиль): RTL read-only по умолчанию; обязательное исследование репозитория и адаптация под его раскладку (DUT/TB/filelist/скрипты/документация); CRT-first методология (constrained random + coverage-driven, directed-тесты только на bring-up и труднодостижимые углы); соглашения SV/UVM (суффиксы имён, factory, `uvm_config_db`, clocking blocks, objections, логирование, SVA на интерфейсах, covergroups в `uvm_subscriber`); осознанный выбор симулятора (QuestaSim — полный UVM/X/coverage sign-off, Verilator — быстрый линт и регрессии); автоматизация через Pydoit (`dodo.py` как единая точка входа); работа в `git worktree` и артефакты, которые нельзя коммитить; формат verification plan и RTL bug report; двухфазный workflow Plan → Implement → Verify.
- **Файл:** [`agents/agents-md-files/rtl-verification.md`](agents/agents-md-files/rtl-verification.md)

## Практика AI

### `applied-ai-practitioner.md`
- **Описание:** Практик прикладного AI: внедрение AI в быт, автоматизация (Zapier/Make/n8n), RAG, MCP, работа с API (Anthropic/OpenAI/Google), function calling, evals. Акцент на практичность и риски.
- **Оригинал на Диске:** `Google AI Studio/Специалист в практическом применении AI-технологий.md`
- **Файл:** [`ai-practice/applied-ai-practitioner.md`](ai-practice/applied-ai-practitioner.md)

## Юриспруденция

### `legal-advisor.md`
- **Описание:** Юридический консультант: гражданское и трудовое право, анализ ситуаций, разъяснение законов, подготовка документов (договоры/претензии/иски), стратегия.
- **Оригинал на Диске:** `Юридический консультант.md`
- **Файл:** [`legal/legal-advisor.md`](legal/legal-advisor.md)

## Продукт и игра (AI-driven TTRPG Engine)

### `ai-driven-tts-game-designer.md`
- **Описание:** Product Manager / Product Lead: проектирование AI-driven текстовой тактической RPG-платформы (TTRPG Engine) — от концепции до структурированной реализуемой системы на стыке Product, Game Design, AI/LLM, UX/UI, архитектуры, бэкенд/фронтенд, игровых систем, QA, аналитики, монетизации, проект-менеджмента. Упор — на обоснованные решения, формализацию требований и задач, а не на генерацию идей.
- **Файл:** [`product/ai-driven-tts-game-designer.md`](product/ai-driven-tts-game-designer.md)

## Hermes Agent (личность и профиль)

Личный конфиг-промпт агента Hermes Agent: базовый system prompt. Имя файла сохранено как у исходного конфига (`SOUL.md`), чтобы связь с рабочим окружением была однозначной. Профиль пользователя (`USER.md`) в базе не хранится — живёт в рантайме Hermes и ведётся отдельно.

### `SOUL.md`
- **Описание:** Базовый system prompt агента: роль и стиль (прямота, структура, «факты / допущения / рекомендации»), языковая политика (ответы по-русски), принципы качества для RTL/верификации и кода (адаптация под проект, чистый воркспейс, фиксированный flow вместо хардкода команд, комментарии и логи), политика git (ветки `feat_ai/*`, формат Conventional Commits, PR без самовольного мержа) и протокол сложных задач (нумерованные предложения со статусами Open/Decision, короткие ответы вроде `3b`).
- **Оригинал файла:** `SOUL.md`
- **Файл:** [`agents/hermes-agent/SOUL.md`](agents/hermes-agent/SOUL.md)
- **Примечание:** снапшот ручной выгрузки. Живая версия конфига, загружаемая в рантайм, может отличаться — сверяй перед использованием как источника правды.

## Скиллы (пакеты)

Полные пакеты навыков Hermes (SKILL.md + references/assets/scripts), хранятся распакованным деревом — 1:1 копия пакета, чтобы можно было скопировать папку в `~/.hermes/skills/<категория>/` и пользоваться, либо отдиффить изменения.

### `building-uvm-block-env/` — v0.7.7
- **Описание:** Сборка самодостаточных black-box UVM 1.2 окружений под QuestaSim 2021.1+ из `.sv`-хедера модуля или текстового спека. Ключевые контракты: обязательный «шлюз уточнений» (никаких файлов до ответов пользователя, Architecture Passport в чате), каноническая раскладка `<dut>_uvm_tb/`, Zero Build / Zero Litter (никаких Makefile/`*.do`/dodo.py в воркспейсе), и двухконтурная статическая проверка `pyslang` + `svsa` (Verible/Verilator) до exit 0. Отдельно описаны: выбор API под версию UVM, которую реально несёт симулятор (детект по заголовку `sim.log`, а не по README репозитория); реструктуризация существующего бенча (перенос имён через `git mv` с зеркалами в `TOP_MODULE`/`wave.do`/runner-списках, перенос проверок из тестов в scoreboard/SVA); границы переиспользования VIP-агентов; бюджет комментариев (≤ 20 %, `comment_ratio.py`) и механическое доказательство «только комментарии» (`code_equal.py`); нюансы runner-owned бенчей (`dodo.py` + `tb_defs.py`) и питфоллы QuestaSim (`vsim-7033`, `vlog-2911`, bind SVA, factory на abstract-классах, кириллица в runtime-строках).
- **Состав:** `SKILL.md`, `references/{spec_gaps_and_vplan, questa_uvm_patterns, dpi_c_guide, repo_owned_bench_checks, bench-test-rename, rtl_dead_branch_triage, uvm_report_format, vip_agent_boundaries}.md`, `assets/{tb.verible_lint, tb_shell.verilator_lint.vlt, uvm_pkg_stub.sv, uvm_min_stub/{uvm_macros.svh, uvm_pkg.sv}}`, `scripts/{validate_uvm_tb, pyslang_check, code_equal, comment_ratio}.py` (итого 18 файлов).
- **Файл:** [`agents/skills/verification/building-uvm-block-env/SKILL.md`](agents/skills/verification/building-uvm-block-env/SKILL.md)
- **Примечание:** скилл написан под контейнер `fpga-env` и требует `pyslang >= 12.1.0`, `svsa` (verible + verilator 5.052+), `g++ -std=c++17`, QuestaSim 2021.1+. В текущем WSL-окружении эти инструменты не установлены — валидатор здесь не запустится, пока не появятся. Ожидаемый путь установки: `~/.hermes/skills/verification/building-uvm-block-env/`; `related_skills: [verification-harness-audit]` в базу не входит.
- **Оригинал файла:** `building-uvm-block-env.zip` (распакован, CRLF → LF); текущая версия пакета в базе — v0.7.7


### `autonomous-ai-agents/prompts-kb-sync/` — v0.2.1
- **Описание:** Sync Hermes skills and SOUL.md with a prompts-kb repo.
- **Состав:** `SKILL.md`, `scripts/{pkb_sync.py}` (итого 2 файлов)
- **Файл:** [`agents/skills/autonomous-ai-agents/prompts-kb-sync/SKILL.md`](agents/skills/autonomous-ai-agents/prompts-kb-sync/SKILL.md)
- **Примечание:** выгружено из локальной установки Hermes; проверь описание и требования перед merge. Ожидаемый путь установки: `~/.hermes/skills/autonomous-ai-agents/prompts-kb-sync/`.
- **Оригинал файла:** локальная установка Hermes `autonomous-ai-agents/prompts-kb-sync`, v0.2.1; переводы строк нормализованы в LF.


### `verification/pydoit-qsim-runner/` — v1.0.0
- **Описание:** Правка и диагностика pydoit-раннера QuestaSim: `dodo.py` / `scripts/py/dodo.py`, `scripts/py/qsim/`, `tb_defs*.py` и контракт env-переменных с `scripts/tcl/qsim.tcl`; разбор «задача не пересобралась» и работа с кэшем/зависимостями doit.
- **Состав:** `SKILL.md`, `references/{root-runner-refactor.md, simulator-toggles.md}` (итого 3 файла).
- **Файл:** [`agents/skills/verification/pydoit-qsim-runner/SKILL.md`](agents/skills/verification/pydoit-qsim-runner/SKILL.md)
- **Примечание:** описывает раннер проекта VPO verification (`dodo.py` + `qsim/`); пути и имена задач — из этого репозитория. Ожидаемый путь установки: `~/.hermes/skills/verification/pydoit-qsim-runner/`.
- **Оригинал файла:** локальная установка Hermes `verification/pydoit-qsim-runner`, v1.0.0; переводы строк нормализованы в LF.

### `verification/rtl-module-spec-pages/` — v1.0.0
- **Описание:** Написание wiki-страниц спецификации на RTL-модуль для VPO wiki (`docs/wiki/Документация-на-RTL-модули/…`): извлечение чёрно-ящичных фактов из RTL и заполнение разделов шаблона (Модуль → Параметры → Сигналы → Функциональность → Тестовый план), подъём статуса модуля в индексе группы, связывание новой страницы с существующими.
- **Состав:** `SKILL.md`, `references/{ads1220-derived-timing.md}`, `templates/{section1.md}` (итого 3 файла).
- **Файл:** [`agents/skills/verification/rtl-module-spec-pages/SKILL.md`](agents/skills/verification/rtl-module-spec-pages/SKILL.md)
- **Примечание:** границы «кто владеет фактом», якоря и EOL отданы скиллу `documentation/gitlab-wiki-structure`; здесь — как читать RTL и что писать. Ожидаемый путь установки: `~/.hermes/skills/verification/rtl-module-spec-pages/`.
- **Оригинал файла:** локальная установка Hermes `verification/rtl-module-spec-pages`, v1.0.0; переводы строк нормализованы в LF.

### `verification/verification-harness-audit/` — v0.1.0
- **Описание:** Аудит и проектирование раннер-слоя верификационного репозитория и потока покрытия: задачи `dodo.py`, `scripts/py/dispatch/*`, `scripts/py/qsim/*`, `scripts/tcl/qsim.tcl`, хранение и merge покрытия, seed-хендлинг, регрессия и архив прогонов; разбор «покрытие неполное / перезаписано / не накапливается между прогонами». Сам UVM-бенч — у `building-uvm-block-env`.
- **Состав:** `SKILL.md`, `references/{coverage-per-seed.md, regression-and-coverage-archives.md, verification-plan-yaml.md}` (итого 4 файла).
- **Файл:** [`agents/skills/verification/verification-harness-audit/SKILL.md`](agents/skills/verification/verification-harness-audit/SKILL.md)
- **Примечание:** сводка по раннеру и потоку покрытия в проекте VPO verification; ссылки на `dodo.py`, `dispatch/plan.py`, `PLAN_FILE` и архивы регрессии/покрытия — из него же. Ожидаемый путь установки: `~/.hermes/skills/verification/verification-harness-audit/`.
- **Оригинал файла:** локальная установка Hermes `verification/verification-harness-audit`, v0.1.0; переводы строк нормализованы в LF.

### `software-development/merge-request-preparation/` — v0.1.0
- **Описание:** Подготовка законченной ветки к ревью и мержу в `develop`/`main`: анализ дивергенции, список того, что надо привести в порядок до мержа, готовое merge/MR-сообщение и команды для владельца. Пушить и мержить самостоятельно не принято.
- **Состав:** `SKILL.md`, `templates/{merge-message.md}` (итого 2 файла).
- **Файл:** [`agents/skills/software-development/merge-request-preparation/SKILL.md`](agents/skills/software-development/merge-request-preparation/SKILL.md)
- **Примечание:** ожидаемый путь установки: `~/.hermes/skills/software-development/merge-request-preparation/`.
- **Оригинал файла:** локальная установка Hermes `software-development/merge-request-preparation`, v0.1.0; переводы строк нормализованы в LF.

### `software-development/python-cli-subcommands/` — v1.0.0
- **Описание:** Добавление в Python-CLI явных подкоманд (`lint`, `report`, …) и миграция старых «голых» команд с сохранением обратной совместимости argparse (алиасы, порядок парсинга, тесты, которые дёргают парсер напрямую).
- **Состав:** `SKILL.md`, `references/{argparse-subcommand-compat.md}` (итого 2 файла).
- **Файл:** [`agents/skills/software-development/python-cli-subcommands/SKILL.md`](agents/skills/software-development/python-cli-subcommands/SKILL.md)
- **Примечание:** ожидаемый путь установки: `~/.hermes/skills/software-development/python-cli-subcommands/`.
- **Оригинал файла:** локальная установка Hermes `software-development/python-cli-subcommands`, v1.0.0; переводы строк нормализованы в LF.

### `documentation/gitlab-wiki-structure/` — v1.0.0
- **Описание:** Структура и правила GitLab wiki (`*.wiki.git`): `Home.md` и `_sidebar.md`, вложенность через директории, относительные ссылки и расширение href, изображения, mermaid, правило «один факт — один владелец», проверка утверждений на локальном тулчейне, владение фактом. Плюс скрипты `check_wiki_links.py` и `preview_mirror.py`.
- **Состав:** `SKILL.md`, `references/{vscode-preview-links.md}`, `scripts/{check_wiki_links.py, preview_mirror.py}` (итого 4 файла).
- **Файл:** [`agents/skills/documentation/gitlab-wiki-structure/SKILL.md`](agents/skills/documentation/gitlab-wiki-structure/SKILL.md)
- **Примечание:** в локальной установке Hermes пакет лежал плоско (`skills/gitlab-wiki-structure/`); в базе — в категории `documentation`. `version` в frontmatter отсутствовал, в INDEX проставлен v1.0.0. Ожидаемый путь установки: `~/.hermes/skills/documentation/gitlab-wiki-structure/`.
- **Оригинал файла:** локальная установка Hermes `gitlab-wiki-structure`, переводы строк нормализованы в LF.

### `documentation/project-docs-consolidation/` — v1.1.0
- **Описание:** Консолидация документации проекта после интенсивной разработки: заметки → дерево документов, дубликаты → ссылки. Инварианты «один факт — один владелец» и «state не смешивается с record» (история — в ADR/CHANGELOG); скрипты `check_docs.py`, `check_wiki_links.py`, шаблоны индекса и глоссария.
- **Состав:** `SKILL.md`, `references/{gitlab-wiki.md, terminology-audit.md, wiki-submodule-migration.md}`, `scripts/{check_docs.py, check_wiki_links.py}`, `templates/{docs-index.md, glossary.md}` (итого 8 файлов).
- **Файл:** [`agents/skills/documentation/project-docs-consolidation/SKILL.md`](agents/skills/documentation/project-docs-consolidation/SKILL.md)
- **Примечание:** в локальной установке Hermes пакет лежал плоско (`skills/project-docs-consolidation/`); в базе — в категории `documentation`. Ожидаемый путь установки: `~/.hermes/skills/documentation/project-docs-consolidation/`.
- **Оригинал файла:** локальная установка Hermes `project-docs-consolidation`, v1.1.0; переводы строк нормализованы в LF.


### `software-development/plan/` — v2.1.0
- **Описание:** Пишет markdown-план в `.hermes/plans/` — только план, без выполнения работ.
- **Состав:** `SKILL.md` (итого 1 файлов)
- **Файл:** [`agents/skills/software-development/plan/SKILL.md`](agents/skills/software-development/plan/SKILL.md)
- **Примечание:** выгружено из локальной установки Hermes; проверь описание и требования перед merge. Ожидаемый путь установки: `~/.hermes/skills/software-development/plan/`.
- **Оригинал файла:** локальная установка Hermes `software-development/plan`, v2.1.0; переводы строк нормализованы в LF.


### `software-development/technical-spec-authoring/` — v1.2.0
- **Описание:** Превращает идею в ТЗ, план работ и технический список; формат и структуру ведёт по разделам.
- **Состав:** `SKILL.md`, `references/{agent-tool-interface.md,source-diving.md}`, `scripts/{section.py}` (итого 4 файлов)
- **Файл:** [`agents/skills/software-development/technical-spec-authoring/SKILL.md`](agents/skills/software-development/technical-spec-authoring/SKILL.md)
- **Примечание:** выгружено из локальной установки Hermes; проверь описание и требования перед merge. Ожидаемый путь установки: `~/.hermes/skills/software-development/technical-spec-authoring/`.
- **Оригинал файла:** локальная установка Hermes `software-development/technical-spec-authoring`, v1.2.0; переводы строк нормализованы в LF.


### `software-development/repo-hygiene/` — v1.0.0
- **Описание:** Приводит репозиторий в порядок: аудит дрейфа (доки/конфиги/артефакты) и чистка истории.
- **Состав:** `SKILL.md`, `references/{audit-checks.md}` (итого 2 файлов)
- **Файл:** [`agents/skills/software-development/repo-hygiene/SKILL.md`](agents/skills/software-development/repo-hygiene/SKILL.md)
- **Примечание:** выгружено из локальной установки Hermes; проверь описание и требования перед merge. Ожидаемый путь установки: `~/.hermes/skills/software-development/repo-hygiene/`.
- **Оригинал файла:** локальная установка Hermes `software-development/repo-hygiene`, v1.0.0; переводы строк нормализованы в LF.

## Служебное / meta

### `gas-applet-config--file-transfer-to-vps.json`
- **Описание:** Конфигурация Google AI Studio апплета «Передача файлов на VPS сервер» (runSettings: модель, температура, safety, tools). Не промпт — сохранено как контекст происхождения.
- **Оригинал на Диске:** `Google AI Studio/Передача файлов на VPS сервер`
- **Файл:** [`meta/gas-applet-config--file-transfer-to-vps.json`](meta/gas-applet-config--file-transfer-to-vps.json)

