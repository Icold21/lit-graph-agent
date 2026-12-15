# Демонстрация LitGraphAgent — КП3

Регламент: **5 минут доклада и демонстрации + 1 минута вопросов.**
Команда №9 AI-RIdium, защита 15 декабря 2026 г., слот 19:54 МСК.

Видео:
- [`video/kp3_demo_live.mp4`](video/kp3_demo_live.mp4) — **52 с, живая
  запись экрана терминала**: реальные команды CLI, QA vault, файлы vault и
  concept hub, `pytest -q` (80 passed) и `verify_metrics.py` (PASS).
  Исходник записи: `make_live_video.py`, сценарий: `demo_live.ps1`.
- [`video/kp3_demo.mp4`](video/kp3_demo.mp4) — озвученный монтаж 1:55 из
  реальных ассетов и вывода CLI; исходник: `make_video_demo.py`.

---

## 1. Что показываем за 5 минут

| Время | Что | Артефакт |
| --- | --- | --- |
| 0:00–0:30 | Титул, проблема и цель (2 слайда) | Слайды 1–2 |
| 0:30–1:05 | Дорожная карта и путь проекта | Слайд 3 |
| 1:05–1:40 | Архитектура: 5 агентов | Слайд 4 |
| 1:40–2:10 | Работающий прототип, vault и граф | Слайд 5 / Obsidian |
| 2:10–2:50 | Качество: LitGraph-E2E и SciERC | Слайд 6 |
| 2:50–3:15 | Воспроизводимость метрик | Слайд 7 |
| 3:15–3:50 | Демонстрация: live-видео и кадры | Слайд 8 |
| 3:50–4:25 | Итоги: ожидания и реальность | Слайд 9 |
| 4:25–4:45 | Команда и вклад | Слайд 10 |
| 4:45–5:00 | Финал | Слайд 11 |

---

## 2. Живая демонстрация (офлайн, локальный запуск)

### 2.1. Проверка за 10 секунд

```bash
litgraph --version
litgraph --team
litgraph --tools
```

Показать: версию CLI, пять ролей и три движка.

### 2.2. Существующий vault

```bash
litgraph --check --id transformer_circuits
```

Ожидаемо:

```text
0 errors, 0 warnings
concepts=57, links=118, notes=68, sources=8,
unresolved_links=0, orphans=0
```

Файлы vault и concept hub:

```bash
Get-ChildItem vaults\transformer_circuits | Select-Object Name
Get-Content 'vaults\transformer_circuits\Concepts\Mechanistic interpretability.md' -TotalCount 12
```

Открыть Obsidian → `vaults/transformer_circuits` → `Ctrl/Cmd + G`.

Показать:

- синие узлы — источники, бирюзовые — концепты;
- крупнейшая компонента: 43 узла, 42 связи;
- concept hub `Mechanistic interpretability`;
- переход по `[[wikilink]]` к источнику;
- обратные ссылки в concept hub.

### 2.3. Инкрементальное обновление (если есть модель)

```bash
litgraph \
  --id "transformer_circuits" \
  --update "Sparse Autoencoders and Superposition" \
  --max-papers 1
```

Показать:

- `search_plan` — какие движки выбрала модель;
- новые источники;
- старые определения не перезаписаны.

### 2.4. Воспроизводимость метрик (без LLM)

```bash
python -m pytest -q
python benchmarks/verify_metrics.py --bootstrap 5000
```

Ожидаемо:

```text
80 passed
PASS: every committed metric matches an independent recomputation.
```

Это ключевой аргумент: метрики не «нарисованы», а пересчитываются из
предсказаний.

---

## 3. Демонстрация без сети

Если сеть или модель недоступны, показываем live-запись и offline-проверки:

```bash
pytest -q
ruff check lit_graph tests benchmarks
python benchmarks/verify_metrics.py --bootstrap 5000
litgraph --check --id transformer_circuits
```

Показать скриншоты и кадры:

- `docs/kp3/video/kp3_demo_live.mp4` — реальная запись экрана (52 с);
- `docs/kp3/assets/demo_live_cli.png`, `demo_live_vault.png`,
  `demo_live_verify.png` — кадры live-демо для слайда 8;
- `docs/kp2/assets/obsidian_graph_example.png` — реальный граф;
- `docs/kp3/assets/terminal_qa.png` — QA без ошибок;
- `docs/kp3/assets/terminal_tests.png` — 80 тестов;
- `docs/kp3/assets/terminal_verify.png` — независимый пересчёт;
- `docs/kp3/assets/quality_kp3.png` — метрики с CI.

---

## 4. Что говорить при показе vault

> Это реальный vault, не макет. В нём 8 источников, 57 концептов, 68 заметок
> и 118 связей. QA не находит ни одной битой ссылки и ни одного сироты.
> Слева — граф, построенный из `[[wikilinks]]`. Справа — concept hub: у него
> есть определение, вес и обратные ссылки на источники. Всё это обычные
> Markdown-файлы, которые можно править руками.

---

## 5. Чек-лист скриншотов

- [x] `litgraph --team` — `terminal_team.png`.
- [x] `litgraph --tools` — `terminal_tools.png`.
- [x] `litgraph --check` — `terminal_qa.png`.
- [x] `pytest -q` — `terminal_tests.png`.
- [x] `verify_metrics.py` — `terminal_verify.png`.
- [x] Live-запись экрана — `video/kp3_demo_live.mp4` и `demo_live_*.png`.
- [x] Граф реального vault — `obsidian_graph_example.png`.
- [x] Метрики с CI — `quality_kp3.png`.
- [x] LitGraph-E2E — `benchmarks/e2e/results/e2e_qwen2.5-3b.png`.
- [x] Дорожная карта — `roadmap_kp3.png`.
- [x] Архитектура — `architecture_kp3.png`.

---

## 6. Если что-то пошло не так

| Проблема | Что делать |
| --- | --- |
| Нет сети | Показать live-видео, скриншоты и offline-проверки |
| Модель не отвечает | Не ждать; перейти к записи и committed-артефактам |
| Obsidian не открывается | Показать `obsidian_graph_example.png` |
| Долгий `create` | Не запускать вживую; использовать существующий vault |
| Вопрос по метрике | Открыть `terminal_verify.png` и `quality_kp3.png` |

---

## 7. Быстрые ответы на вопросы

**Почему 20 абстрактов?**
Regression-выборка; один прогон — час. Ограничение признано, есть план на 100
абстрактов и 3 seed.

**Почему 0.629, а у SOTA 73.4?**
Другая задача: concept F1 zero-shot LLM против span NER/RE, обученного на
SciERC.

**Где доказательство воспроизводимости?**
Фикстура + сырые предсказания + `verify_metrics.py` + 11 тестов скорера.

**Что не сделано?**
Живой поиск через API, калибровка ранжирования и расширенная выборка.
Controlled E2E на SciERC построен; live-API остаётся в backlog. Всё
перечислено в отчёте. Демонстрация записана:
`docs/kp3/video/kp3_demo_live.mp4` (52 с) и `docs/kp3/video/kp3_demo.mp4`
(1:55, озвучка).
