# LitGraphAgent — инструкция по запуску

Документ рассчитан на человека, который впервые открыл репозиторий и хочет
получить работающий vault. Все команды выполняются из корня проекта.

**Репозиторий:** <https://github.com/Icold21/LitGraphAgent>
**Python:** 3.10–3.13
**ОС:** Windows, macOS, Linux
**Лицензия:** MIT

---

## 1. Что нужно перед установкой

| Компонент | Зачем | Проверка |
| --- | --- | --- |
| Python 3.10+ | запуск CLI и тестов | `python --version` |
| Git | клонирование | `git --version` |
| Ollama или API-ключ | LLM-синтез | `ollama --version` |
| 8 ГБ RAM минимум | локальная модель 3–4B | — |

Локальная модель не обязательна, если используется внешний
OpenAI-совместимый API. Без LLM работают только офлайн-тесты и проверка
существующего vault.

---

## 2. Установка

```bash
git clone https://github.com/Icold21/lit-graph-agent.git
cd LitGraphAgent
python -m venv .venv
```

Активация окружения:

```bash
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Установка:

```bash
pip install -e ".[dev]"
```

Проверка:

```bash
litgraph --version
litgraph --team
litgraph --tools
```

Ожидаемо:

- версия `litgraph-agent 0.x`;
- таблица пяти ролей;
- каталог из трёх движков: `semantic_scholar`, `arxiv`, `web`.

---

## 3. Настройка `.env`

Создайте `.env` в корне проекта. **Не коммитьте его.**

### Вариант A. Локальная Ollama

```bash
LLM_API_KEY=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=qwen3.5:4b
DEFAULT_VAULTS_DIR=./vaults
```

Подготовка модели:

```bash
ollama pull qwen3.5:4b
ollama serve
```

Если 4B не помещается в память, используйте `qwen2.5:3b`.

### Вариант B. Внешний API

```bash
LLM_API_KEY=sk-your-key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
DEFAULT_VAULTS_DIR=./vaults
```

Подходит любой OpenAI-совместимый endpoint.

### Полезные параметры

```bash
MAX_PAPERS_PER_RUN=5
MIN_PAPERS_PER_RUN=2
MAX_SEARCH_CANDIDATES=15
ENABLE_ELBOW_CUTOFF=true
SEARCH_ROUTER_ENABLED=true
MIN_CONCEPT_PAPERS=2
MAX_CONCEPTS_PER_PAPER=8
LLM_TIMEOUT=600
LLM_MAX_RETRIES=3
CACHE_ENABLED=true
```

`LLM_TIMEOUT=600` важен для медленных reasoning-моделей на длинных абстрактах.

---

## 4. Первый запуск

```bash
litgraph \
  --id "transformer_circuits" \
  --topic "Mechanistic Interpretability and Induction Heads in Transformers" \
  --requirements "Peer-reviewed or high-impact preprints published after 2021" \
  --format "APA 7th" \
  --max-papers 5
```

Что произойдёт:

1. модель выберет поисковые движки и обоснует выбор;
2. Retrieval выполнит поиск, дедупликацию и fallback при нехватке статей;
3. Prompt проверит релевантность теме и требованиям;
4. ранжирование отсортирует кандидатов, elbow отсечёт хвост;
5. для каждой статьи будет построен синтез и извлечены концепты;
6. Graph запишет vault;
7. QA проверит ссылки, frontmatter, дубли и целостность.

Ожидаемое время: 5–15 минут на 5 статей при локальной 4B-модели. Первый запуск
дольше из-за загрузки модели.

---

## 5. Что получилось

```text
vaults/transformer_circuits/
├── Formatted_Bibliography.md
├── _Bibliography.md
├── _Overview_Synthesis.md
├── _Agent_Activity.md
├── _state.json
├── references.bib
├── Sources/
│   ├── <paper title>.md
│   └── <external reference>.md
└── Concepts/
    └── <concept>.md
```

На что смотреть:

| Файл | Что показывает |
| --- | --- |
| `Sources/*.md` | Frontmatter, citation, summary, findings, methodology, concepts |
| `Concepts/*.md` | Определение, вес, обратные ссылки на источники |
| `_Agent_Activity.md` | Какой агент что сделал и сколько занял |
| `_state.json` | `search_plan`, статьи, концепты, рёбра |
| `_Bibliography.md` | Интерактивная библиография с `[[links]]` |
| `references.bib` | BibTeX для внешних инструментов |

Проверка:

```bash
litgraph --list
litgraph --check --id transformer_circuits
```

Ожидаемо: `0 errors`, warnings перечислены с путями и кодами.

---

## 6. Инкрементальное обновление

```bash
litgraph \
  --id "transformer_circuits" \
  --update "Sparse Autoencoders and Superposition in Language Models" \
  --max-papers 3
```

Что происходит:

- загружается `_state.json`;
- новая директива добавляется к теме;
- новые статьи проходят ingestion;
- старые определения концептов не перезаписываются;
- в конце состояние сохраняется и выполняется QA.

Проверьте, что старые заметки не изменились:

```bash
git diff -- vaults/transformer_circuits/Sources
```

Если vault не под git, сравните время изменения файлов до и после.

---

## 7. Deep-режим

```bash
litgraph \
  --id "transformer_circuits" \
  --update "Induction heads" \
  --deep \
  --max-papers 2
```

Deep-режим:

- скачивает open-access PDF;
- извлекает текст по страницам;
- привязывает упоминания концептов к страницам;
- добавляет page references в concept hubs.

Требует `pypdf` (уже в зависимостях) и работает медленнее.

---

## 8. Офлайн-проверки без LLM

Эти команды не требуют сети и модели:

```bash
pytest -q
ruff check lit_graph tests benchmarks
python benchmarks/verify_metrics.py --bootstrap 5000
```

Ожидаемо:

```text
80 passed
All checks passed!
PASS: every committed metric matches an independent recomputation.
```

Проверка существующего vault:

```bash
litgraph --check --id transformer_circuits
```

---

## 9. Воспроизведение метрик

### Быстрая проверка (без LLM)

```bash
python benchmarks/verify_metrics.py --bootstrap 5000 \
  --compare benchmarks/results/scierc_qwen3.5-4b.json
```

Скрипт берёт:

- `benchmarks/fixtures/scierc20.json` — 20 абстрактов и gold-разметку;
- `benchmarks/results/scierc_qwen3.5-4b-prompt8.json` — предсказания модели;
- `benchmarks/e2e/results/e2e_qwen2.5-3b.json` — 19 тем полного E2E;
- `benchmarks/e2e/scenarios.json` — замороженные темы и qrels.

И заново считает SciERC, а для E2E пересчитывает retrieval и selection по
`ranked_ids` / `selected_ids` и qrels, extraction — по сохранённым counts.
Если число не совпало — exit code 1.

Полный E2E-прогон (нужна Ollama и SciERC raw data):

```bash
python benchmarks/e2e/run_e2e.py \
  --data-dir ./raw_data \
  --model qwen2.5:3b \
  --papers 5 \
  --output benchmarks/e2e/results/e2e_qwen2.5-3b.json
```

### Полный прогон (нужна модель)

```bash
curl -L -o sciERC_raw.tar.gz \
  https://nlp.cs.washington.edu/sciIE/data/sciERC_raw.tar.gz
tar -xzf sciERC_raw.tar.gz

python benchmarks/scierc_benchmark.py \
  --data-dir ./raw_data \
  --limit 20 \
  --seed 42 \
  --model qwen3.5:4b \
  --base-url http://localhost:11434/v1 \
  --output benchmarks/results/scierc_rerun.json
```

Замечания:

- выборка воспроизводится по `seed=42` и `limit=20`;
- извлечение чекпоинтится в `.jsonl`, прерванный прогон продолжается;
- один прогон на 20 абстрактах занимает около часа на 4B;
- `temperature=0.2`, поэтому числа могут немного отличаться между запусками.

График:

```bash
python benchmarks/plot_results.py \
  benchmarks/results/scierc_qwen3.5-4b-prompt8.json
```

---

## 10. Obsidian

1. Откройте Obsidian.
2. **Open folder as vault**.
3. Выберите `vaults/transformer_circuits`.
4. `Ctrl/Cmd + G` — graph view.

Граф строится из `[[wikilinks]]`. Если ссылка не разрешается, QA покажет
`unresolved link`.

---

## 11. Частые проблемы

| Симптом | Причина | Решение |
| --- | --- | --- |
| `LLM_API_KEY` не найден | нет `.env` | Создайте `.env` в корне |
| `Connection refused` | Ollama не запущена | `ollama serve` |
| `model not found` | модель не скачана | `ollama pull qwen3.5:4b` |
| Таймаут на длинном абстракте | медленная модель | `LLM_TIMEOUT=600`, `LLM_MAX_RETRIES=3` |
| `0 papers found` | тема слишком узкая | Ослабьте requirements, добавьте `--engines arxiv,web` |
| Elbow отсекает всё | слишком агрессивный cutoff | `--no-elbow` |
| Роутер выбирает не тот движок | недетерминизм LLM | `--engines` или `--no-router` |
| `litgraph: command not found` | окружение не активировано | Активируйте `.venv`, переустановите |
| QA: unresolved link | заметка удалена вручную | Восстановите ссылку или удалите её |
| Бенчмарк падает на JSON | модель вернула невалидный JSON | Повторите; harness пишет `failures` |

Полные логи: `--verbose`.

---

## 12. Чек-лист чистого окружения

- [ ] Python 3.10–3.13.
- [ ] `pip install -e ".[dev]"` без ошибок.
- [ ] `litgraph --version` работает.
- [ ] `litgraph --team` показывает 5 ролей.
- [ ] `litgraph --tools` показывает 3 движка.
- [ ] `pytest -q` — 80 passed.
- [ ] `ruff check lit_graph tests benchmarks` — без ошибок.
- [ ] `python benchmarks/verify_metrics.py` — PASS.
- [ ] `litgraph --check --id transformer_circuits` — 0 errors.
- [ ] `.env` не добавлен в git.

---

## 13. Безопасность

- Не коммитьте `.env`, ключи и токены.
- Не вставляйте реальные ключи в отчёты, скриншоты и презентации.
- Перед публикацией архива проверьте `git status` и историю.
- Внешние API могут логировать запросы; для чувствительных тем используйте
  локальную Ollama.
