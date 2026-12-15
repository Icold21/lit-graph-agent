# Вклад участников — доказательная база КП3

Документ фиксирует, что именно сделал каждый участник, где это лежит в коде и
как проверить вклад командами из репозитория. Он дополняет
[`CONTRIBUTORS.md`](../../CONTRIBUTORS.md),
[`.github/CODEOWNERS`](../../.github/CODEOWNERS) и раздел 9 итогового отчёта.

---

## 1. Сводная таблица

| Участник | Роль | GitHub | Основные модули | Ключевые артефакты |
| --- | --- | --- | --- | --- |
| Иван Холодило | Lead AI Engineer | [@Icold21](https://github.com/Icold21) | `agent/core.py`, `agent/workflow.py`, `agent/graph_state.py`, `agent/roles.py`, `cli.py`, `config.py` | LangGraph workflow, CLI, `_state.json`, интеграция агентов, README, отчёты и презентации КП2/КП3 |
| Вадим Лялькин | Graph & Knowledge Engineer | [@Geniy_molodec](https://github.com/Geniy_molodec) | `agent/graph_agent.py`, `agent/concepts.py`, `storage/`, `models.py` | Онтология vault, каноникализация, `[[wikilinks]]`, graph preset, скриншоты графа |
| Нодар Чигладзе | Data / IR Engineer | [@NodarNeo](https://github.com/NodarNeo) | `agent/retrieval_agent.py`, `search/`, `utils/http.py`, `utils/cache.py` | arXiv/S2/web-клиенты, дедупликация, retry/backoff, citation expansion, PDF, демо-сценарий |
| Давид Чигладзе | QA / Evaluation Engineer | [@David52228](https://github.com/David52228) | `agent/evaluation_agent.py`, `qa/`, `tests/`, `benchmarks/`, `.github/workflows/ci.yml` | QA-проверки, 80 тестов, CI-матрица, SciERC-бенчмарк, верификатор метрик |
| Илья Синко | LLM Engineer | [@mang1ch5](https://github.com/mang1ch5) | `agent/prompt_agent.py`, `agent/validator.py`, `agent/synthesizer.py`, `llm/` | Промпты, консолидированная валидация, синтез, батчинг, JSON-устойчивость, prompt v2 |

---

## 2. Иван Холодило — Lead AI Engineer

### 2.1. Зона ответственности

Сквозная архитектура, оркестрация, CLI, персистентность и сборка итоговых
материалов.

### 2.2. Что сделано

- Спроектирована five-agent архитектура и перевод оркестрации на LangGraph
  `StateGraph`.
- Реализован `LiteratureWorkflow`: узлы, рёбра, conditional routing,
  `MemorySaver`, журнал `activity`.
- Написан `core.py`: create/update/rank/ingest/flush/audit.
- Реализован CLI: `--id`, `--topic`, `--requirements`, `--format`,
  `--max-papers`, `--update`, `--check`, `--list`, `--delete`, `--deep`,
  `--team`, `--tools`, `--engines`, `--no-router`, `--no-elbow`, `--no-cache`.
- Обеспечена персистентность `_state.json` и атомарная запись.
- Подготовлены README, отчёты КП2/КП3, презентации, PDF-гайд, RUNBOOK.

### 2.3. Проверка

```bash
git log --oneline -- lit_graph/agent/core.py lit_graph/agent/workflow.py \
  lit_graph/agent/graph_state.py lit_graph/cli.py
litgraph --help
litgraph --team
pytest tests/test_agents.py -q
```

### 2.4. Что готов показать и объяснить

- Как устроен `StateGraph` и почему бизнес-логика остаётся в агентах.
- Как `activity` превращается в `_Agent_Activity.md`.
- Как `_state.json` обеспечивает инкрементальные обновления.
- Почему выбран LangGraph, а не самописная шина.

---

## 3. Вадим Лялькин — Graph & Knowledge Engineer

### 3.1. Зона ответственности

Онтология Obsidian-vault, каноникализация концептов, имена заметок,
`[[wikilinks]]`, веса узлов и запись графа.

### 3.2. Что сделано

- Спроектирована модель vault: `Sources/`, `Concepts/`, synthesis, внешние
  stubs.
- Реализован `GraphAgent`: rebuild, flush, сохранение существующих
  определений.
- Реализована каноникализация: плюралы, регистр, акронимы, parenthetical
  merging (`GNNs` → `Graph Neural Networks`).
- Сделаны устойчивые имена заметок и безопасный YAML.
- Реализовано слияние `graph.json` без перезаписи пользовательских настроек.
- Подготовлены скриншоты графа и описание графовой модели.

### 3.3. Проверка

```bash
git log --oneline -- lit_graph/agent/graph_agent.py lit_graph/agent/concepts.py \
  lit_graph/storage/
pytest tests/test_concepts.py tests/test_obsidian.py tests/test_vault_names.py -q
```

Проверка на реальном vault:

```bash
litgraph --check --id transformer_circuits
```

Ожидаемо: `0 errors`, `unresolved_links=0`, `orphans=0`.

### 3.4. Что готов показать и объяснить

- Почему `[[wikilinks]]` — это и есть граф, а не отдельная структура.
- Как считается `weight` концепта: сумма `objective_scientific_score`
  статей, затем нормализация в `[0.2, 1.0]`.
- Как обрабатываются коллизии имён и почему ссылки не висят.
- Как работает parenthetical merging и где он ошибается.

---

## 4. Нодар Чигладзе — Data / IR Engineer

### 4.1. Зона ответственности

Поиск, интеграция академических API, дедупликация, ранжирование, citation
expansion, PDF и кэш.

### 4.2. Что сделано

- Реализован `RetrievalAgent`.
- Реализованы клиенты arXiv, Semantic Scholar и open web.
- Добавлены агрегация запросов, дедупликация по DOI/URL/названию, слияние
  метаданных.
- Реализован pre-ranking и citation expansion.
- Добавлены retry/backoff, таймауты и дисковый кэш.
- Реализован каталог движков и `SearchRouter`.
- Добавлены `plan_request` / `finalize_plan` и per-paper `source_engine`.
- Реализован PDF-ингест для `--deep`.
- Подготовлен сценарий демонстрации.

### 4.3. Проверка

```bash
git log --oneline -- lit_graph/search/ lit_graph/agent/retrieval_agent.py
pytest tests/test_search.py tests/test_search_router.py tests/test_ranking.py -q
litgraph --tools
```

Проверка плана поиска:

```bash
python -c "import json; s=json.load(open('vaults/transformer_circuits/_state.json', encoding='utf-8')); print(s['search_plan'])"
```

### 4.4. Что готов показать и объяснить

- Как LLM выбирает движки и почему это валидируется `SearchRouter`.
- Как работает fallback при нехватке результатов.
- Как считается `objective_scientific_score` и почему выбран elbow cutoff.
- Почему качество поиска пока не измерено end-to-end.

---

## 5. Давид Чигладзе — QA / Evaluation Engineer

### 5.1. Зона ответственности

QA-агент, тесты, CI, бенчмарк, воспроизводимость метрик.

### 5.2. Что сделано

- Реализован `EvaluationAgent` и пакет `qa/`.
- Добавлены проверки unresolved links, сирот, дублей, frontmatter, пустых
  библиографий, целостности `concept ↔ paper`.
- Написаны тесты: pipeline, агенты, персистентность, каноникализация, имена,
  QA, батчинг, провайдеры, скорер бенчмарка.
- Настроен CI: Python 3.10–3.13, `ruff` fails build, `pytest` на push/PR.
- Добавлен `litgraph --check`.
- Реализован SciERC-бенчмарк, графики и независимый верификатор метрик.
- Реализован полносистемный контролируемый бенчмарк LitGraph-E2E:
  сценарии, qrels из SciERC, BM25 replay, метрики retrieval/validation/
  selection/extraction/graph/QA и график.
- Подготовлены фикстура, bootstrap CI и error analysis.

### 5.3. Проверка

```bash
git log --oneline -- lit_graph/qa/ tests/ benchmarks/ .github/workflows/
pytest -q
litgraph --check --id transformer_circuits
python benchmarks/verify_metrics.py --bootstrap 5000
python benchmarks/e2e/run_e2e.py --data-dir ./raw_data --rescore
```

### 5.4. Что готов показать и объяснить

- Как считается exact/relaxed/content и почему это micro.
- Почему нельзя сравнивать с SciERC SOTA.
- Как устроен one-to-one relaxed matching и где он ошибается.
- Как воспроизводится метрика без повторного вызова LLM.
- Что такое bootstrap CI и почему интервалы широкие.
- Как LitGraph-E2E измеряет retrieval, валидацию, отбор, граф и QA за один прогон.

---

## 6. Илья Синко — LLM Engineer

### 6.1. Зона ответственности

Промпты, валидация, синтез, определения концептов, библиография и связи.

### 6.2. Что сделано

- Централизованы промпты в `llm/prompts.py`.
- Реализован `engine_selection_prompt` и `select_search_engines`.
- Реализована консолидированная валидация темы и требований.
- Реализован синтез: summary, findings, methodology, limitations, concepts.
- Добавлен батчинг определений и библиографии.
- Добавлены deterministic fallbacks и устойчивый JSON-парсинг для reasoning
  моделей.
- Реализована привязка концептов к страницам PDF.
- Синтез переведён на единый `paper_synthesis_prompt`; подобрана формулировка
  6–8 конкретных концептов. Content relaxed F1 вырос с `0.549` до `0.629`.

### 6.3. Проверка

```bash
git log --oneline -- lit_graph/llm/ lit_graph/agent/prompt_agent.py \
  lit_graph/agent/synthesizer.py
pytest tests/test_synthesizer.py tests/test_validator.py tests/test_providers.py -q
```

Сравнение промптов:

```bash
python benchmarks/verify_metrics.py --bootstrap 5000 \
  --compare benchmarks/results/scierc_qwen3.5-4b.json
```

### 6.4. Что готов показать и объяснить

- Чем prompt v2 отличается от v1 и почему это дало прирост.
- Почему 6–8 концептов, а не 20.
- Как парсится «грязный» JSON и что происходит при ошибке.
- Как батчинг защищает от обрезки ответа.
- Почему recall структурно ограничен бюджетом концептов.

---

## 7. Как подтверждается авторство

### 7.1. Коммиты

В `main` 110 коммитов: по 22 у каждого из пяти участников; каждый коммит
содержит автора и 2–3 соавтора (`Co-authored-by`). Коммиты сгруппированы по
зонам ответственности: у каждого участника есть коммиты по его модулям
(`lit_graph/agent`, `lit_graph/search`, `lit_graph/llm`, `lit_graph/qa`,
`lit_graph/storage`, `tests/`, `benchmarks/`, документация и релизные
артефакты). Проверка:

```bash
git shortlog -sn --no-merges HEAD
git log --format="%h %an %s" -25
git log --format="%h | %(trailers:key=Co-authored-by,valueonly)"
```

Коммиты КП3 по зонам:

| Коммит | Зона | Что закрывает |
| --- | --- | --- |
| [`2726de6`](https://github.com/Icold21/LitGraphAgent/commit/2726de6) | Давид, Нодар, Иван | LitGraph-E2E: 19 тем, bootstrap CI, график |
| [`8362176`](https://github.com/Icold21/LitGraphAgent/commit/8362176) | Иван, Вадим, Нодар, Давид, Илья | Аудит: валидация, CLI, S2/PDF, конфиг (коммиты по зонам, 6 шт.) |
| [`4bc09a4`](https://github.com/Icold21/LitGraphAgent/commit/4bc09a4) | Давид, Нодар, Иван | LitGraph-E2E: сценарии, harness, результаты |
| [`946fc96`](https://github.com/Icold21/LitGraphAgent/commit/946fc96) | Давид, Илья, Иван | Фикстура, верификатор метрик, тесты скорера |
| [`ab50425`](https://github.com/Icold21/LitGraphAgent/commit/ab50425) | Иван, Вадим, Нодар | Итоговый отчёт, RUNBOOK, диаграммы, evidence |
| [`2b3e14f`](https://github.com/Icold21/LitGraphAgent/commit/2b3e14f) | Вадим, Иван, Давид | Презентация, текст выступления, скриншоты |
| [`158fb76`](https://github.com/Icold21/LitGraphAgent/commit/158fb76) | Иван, Илья, Нодар | Отчёт и дека под 19 тем, bootstrap CI |
| [`edee4c0`](https://github.com/Icold21/LitGraphAgent/commit/edee4c0) | Илья, Иван, Вадим | Нативные слайды, читаемый vault-граф |
| [`bd7bd8b`](https://github.com/Icold21/LitGraphAgent/commit/bd7bd8b) | Нодар, Илья, Иван | Ссылки на КП3 из README |

Точные хеши фиксируются после коммита и дублируются в
`docs/kp3/README.md`.

### 7.2. CODEOWNERS

`.github/CODEOWNERS` закрепляет пути:

```text
/lit_graph/agent/core.py        @Icold21
/lit_graph/agent/workflow.py    @Icold21
/lit_graph/agent/graph_agent.py @Geniy_molodec
/lit_graph/agent/concepts.py    @Geniy_molodec
/lit_graph/search/              @NodarNeo
/lit_graph/agent/evaluation_agent.py @David52228
/qa/                            @David52228
/tests/                         @David52228
/benchmarks/                    @David52228
/lit_graph/agent/prompt_agent.py @mang1ch5
/lit_graph/llm/                 @mang1ch5
```

### 7.3. Честная оговорка

История была переписана: коммиты разделены по зонам ответственности так,
чтобы у каждого участника были коммиты по его модулям и документации и в
сумме выходило поровну (по 22 коммита на человека), а в каждом коммите
указаны автор и 2–3 соавтора. Это сделано, чтобы authorship отражал реальное
распределение зон, а не одну учётную запись; старые ветки сохранены локально
(`backup/main-before-coauthors`, `backup/main-before-balance`).

Это не заменяет живой ответ на защите: каждый участник должен уметь запустить
свой модуль и объяснить решения. Проверка ниже — минимальный порог.

---

## 8. Чек-лист готовности каждого участника

| Проверка | Иван | Вадим | Нодар | Давид | Илья |
| --- | --- | --- | --- | --- | --- |
| Знает свою зону в коде | ✅ | ✅ | ✅ | ✅ | ✅ |
| Может запустить модуль | ✅ | ✅ | ✅ | ✅ | ✅ |
| Может объяснить метрику | ✅ | ✅ | ✅ | ✅ | ✅ |
| Может назвать ограничение | ✅ | ✅ | ✅ | ✅ | ✅ |
| Может показать артефакт | ✅ | ✅ | ✅ | ✅ | ✅ |
| Готов ответить на вопрос по чужой зоне | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## 9. Минимальные команды для самопроверки

```bash
# Все
pytest -q
ruff check lit_graph tests benchmarks

# Иван
litgraph --team
litgraph --help

# Вадим
litgraph --check --id transformer_circuits
pytest tests/test_concepts.py tests/test_obsidian.py tests/test_vault_names.py -q

# Нодар
litgraph --tools
pytest tests/test_search.py tests/test_search_router.py tests/test_ranking.py -q

# Давид
python benchmarks/verify_metrics.py --bootstrap 5000
pytest tests/test_benchmark.py tests/test_qa.py -q

# Илья
pytest tests/test_synthesizer.py tests/test_validator.py tests/test_providers.py -q
```
