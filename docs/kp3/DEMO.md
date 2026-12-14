# Демонстрация LitGraphAgent — КП3

Регламент: 4 минуты презентации и демонстрации, 1 минута вопросов.
Сценарий демо на 1 минуту 55 секунд с озвучкой и реальными артефактами:
[`video/kp3_demo.mp4`](video/kp3_demo.mp4). Исходник сборки:
`make_video_demo.py`.

---

## 1. Что показываем за 4 минуты

| Время | Что | Артефакт |
| --- | --- | --- |
| 0:00–0:15 | Титул | Слайд 1 |
| 0:15–0:45 | Проблема и цель | Слайд 2 |
| 0:45–1:15 | Дорожная карта: план vs факт | Слайд 3 |
| 1:15–1:45 | Архитектура: 5 агентов | Слайд 4 |
| 1:45–2:15 | Работающий прототип, vault и граф | Слайд 5 / Obsidian |
| 2:15–2:50 | Качество: LitGraph-E2E и SciERC | Слайд 6 |
| 2:50–3:15 | Воспроизводимость метрик | Слайд 7 |
| 3:15–3:40 | Изменения плана | Слайд 8 |
| 3:40–3:55 | Команда и вклад | Слайд 9 |
| 3:55–4:00 | Финал | Слайд 10 |

---

## 2. Живая демонстрация (если есть окружение)

### 2.1. Проверка за 10 секунд

```bash
litgraph --version
litgraph --team
litgraph --tools
```

Показать: пять ролей и три движка. Это подтверждает, что CLI собран.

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
python benchmarks/verify_metrics.py --bootstrap 5000
```

Показать:

```text
PASS: every committed metric matches an independent recomputation.
```

Это ключевой аргумент: метрики не «нарисованы», а пересчитываются из
предсказаний.

---

## 3. Демонстрация без сети

Если сеть или модель недоступны:

```bash
pytest -q
ruff check lit_graph tests benchmarks
python benchmarks/verify_metrics.py --bootstrap 5000
litgraph --check --id transformer_circuits
```

Показать скриншоты:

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
- [x] Граф реального vault — `obsidian_graph_example.png`.
- [x] Метрики с CI — `quality_kp3.png`.
- [x] LitGraph-E2E — `benchmarks/e2e/results/e2e_qwen2.5-3b.png`.
- [x] Дорожная карта — `roadmap_kp3.png`.
- [x] Архитектура — `architecture_kp3.png`.

---

## 6. Если что-то пошло не так

| Проблема | Что делать |
| --- | --- |
| Нет сети | Показать скриншоты и offline-проверки |
| Модель не отвечает | Не ждать; перейти к committed-артефактам |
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
перечислено в отчёте. Видеодемо записано: `docs/kp3/video/kp3_demo.mp4`.
