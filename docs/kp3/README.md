# КП3 — финальные материалы LitGraphAgent

**Команда:** №9 AI-RIdium
**Репозиторий:** <https://github.com/Icold21/LitGraphAgent>
**Защита:** 15 декабря 2026 г., слот 19:54 МСК, 5 минут доклада + 1 минута вопросов
**Загрузка:** через форму до 19:30 МСК 15 декабря 2026 г.
**Файлы для формы:** `9_AI-RIdium_отчёт.pdf`, `9_AI-RIdium_презентация.pdf`

Этот каталог — точка входа для проверяющего. Здесь лежат отчёт,
презентация, инструкция по запуску, сценарий демонстрации, диаграммы,
скриншоты и доказательства вклада участников.

---

## 1. Что сдаём

| Требование КП3 | Артефакт |
| --- | --- |
| Итоговый отчёт | [`KP3_REPORT.md`](KP3_REPORT.md), [`KP3_REPORT.pdf`](KP3_REPORT.pdf), [`KP3_REPORT.docx`](KP3_REPORT.docx) |
| Репозиторий с кодом | <https://github.com/Icold21/LitGraphAgent> |
| Инструкция по запуску | [`RUNBOOK.md`](RUNBOOK.md) |
| Описание архитектуры с диаграммами | [`KP3_REPORT.md`](KP3_REPORT.md), [`assets/architecture_kp3.png`](assets/architecture_kp3.png) |
| Работающий прототип | `litgraph` CLI + `vaults/transformer_circuits` |
| Демонстрация | [`video/kp3_demo_live.mp4`](video/kp3_demo_live.mp4) (52 с, реальный экран), [`video/kp3_demo.mp4`](video/kp3_demo.mp4) (1:55, озвучка), [`DEMO.md`](DEMO.md), скриншоты в `assets/` |
| Результаты оценки качества | [`KP3_REPORT.md`](KP3_REPORT.md#6-результаты-оценки-качества), `assets/quality_kp3.png`, `../../benchmarks/e2e/results/e2e_qwen2.5-3b.png` |
| Тестовые данные | [`benchmarks/fixtures/scierc20.json`](../../benchmarks/fixtures/scierc20.json) |
| Код тестирования метрик | [`benchmarks/verify_metrics.py`](../../benchmarks/verify_metrics.py), [`tests/test_benchmark.py`](../../tests/test_benchmark.py) |
| Индивидуальный вклад | [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md), раздел 9 [`KP3_REPORT.md`](KP3_REPORT.md) |
| Презентация | [`kp3_presentation.pptx`](kp3_presentation.pptx), [`kp3_presentation.pdf`](kp3_presentation.pdf), [`KP3_SLIDES.md`](KP3_SLIDES.md) |

---

## 2. Файлы

| Файл | Назначение |
| --- | --- |
| `KP3_REPORT.md` | Итоговый отчёт: идея и актуальность, дорожная карта КП1/КП2, факт, архитектура, прототип, метрики, риски, вклад, ограничения |
| `KP3_REPORT.pdf` | Тот же отчёт в PDF |
| `KP3_REPORT.docx` | Редактируемая версия |
| `KP3_SLIDES.md` | Структура презентации и текст выступления на 5 минут |
| `kp3_presentation.pptx` | Презентация на 11 слайдов |
| `kp3_presentation.pdf` | Та же презентация в PDF |
| `video/kp3_demo_live.mp4` | Live-запись экрана: CLI, vault, 80 тестов, верификатор (52 с) |
| `video/kp3_demo.mp4` | Озвученное видеодемо, 1 мин 55 с |
| `demo_live.ps1`, `make_live_video.py` | Сценарий и запись live-демо через ffmpeg gdigrab |
| `make_video_demo.py` | Генератор озвученного видеодемо из ассетов и SAPI-озвучки |
| `make_slides_kp3.py` | Генератор презентации |
| `RUNBOOK.md` | Установка, настройка, запуск, воспроизведение метрик, troubleshooting |
| `DEMO.md` | Сценарий демонстрации и чек-лист скриншотов |
| `CONTRIBUTIONS.md` | Что сделал каждый участник и как это проверить |
| `make_assets.py` | Генератор диаграмм и скриншотов |
| `make_report_pdf.py` | Сборка отчёта DOCX/PDF |
| `assets/architecture_kp3.png` | Архитектура пяти агентов |
| `assets/roadmap_kp3.png` | План КП1 и фактический статус |
| `assets/quality_kp3.png` | Метрики с bootstrap CI и приростом промпта |
| `assets/quality_slide.png` | Версия графика SciERC для слайда |
| `assets/e2e_slide.png` | График LitGraph-E2E для слайда 6 |
| `assets/demo_live_*.png` | Кадры live-демо для слайда 8 |
| `assets/terminal_*.png` | Скриншоты QA, тестов, верификатора, команды и движков |
| `evidence/*.txt` | Сырые выводы команд, из которых сделаны скриншоты |

---

## 3. Как проверить за 2 минуты

```bash
# 1. Тесты и линтер
pytest -q
ruff check lit_graph tests benchmarks

# 2. Независимый пересчёт метрик
python benchmarks/verify_metrics.py --bootstrap 5000

# 3. QA реального vault
litgraph --check --id transformer_circuits
```

Ожидаемо:

```text
80 passed
All checks passed!
PASS: every committed metric matches an independent recomputation.
0 errors, 0 warnings
```

---

## 4. Что внутри отчёта

1. Идея проекта и актуальность: изменения после КП1, пользователь и заказчик.
2. Исходная дорожная карта из КП1/КП2 и статус всех четырёх вех.
3. План vs факт по областям.
4. Архитектура: пять агентов, состояние, потоки `create`/`update`.
5. Работающий прототип, live-видео и скриншоты.
6. Ссылка на репозиторий и инструкция по запуску.
7. Метрики: SciERC, CI, error analysis и полносистемный LitGraph-E2E.
8. Изменения плана, риски и компенсации.
9. Задачи до финальной защиты и backlog.
10. Индивидуальный вклад: по странице на участника, «Задачи» и «Результат».
11. Итоги, ограничения и отличия от первоначальных ожиданий.

---

## 5. Презентация

11 слайдов, 5 минут:

1. Титул.
2. Проблема и цель.
3. Дорожная карта: план и факт.
4. Архитектура.
5. Реальный vault.
6. Качество: LitGraph-E2E и SciERC.
7. Воспроизводимость.
8. Демонстрация: live-видео и кадры.
9. Итоги: ожидания и реальность.
10. Команда и вклад.
11. Финал.

Текст выступления и ответы на вероятные вопросы: [`KP3_SLIDES.md`](KP3_SLIDES.md).

---

## 6. Ключевые числа

```text
80 тестов · CI 3.10–3.13 · 0 ошибок QA
8 источников · 57 концептов · 68 заметок · 118 связей
SciERC: 20 абстрактов · seed 42 · qwen3.5:4b · 0 падений
F1: 0.422 exact · 0.583 relaxed · 0.629 content relaxed
95% CI content relaxed: 0.557–0.702
Прирост prompt v1 → v2: +0.079 [+0.028; +0.130]
LitGraph-E2E: 19 тем · 5 статей · P@5 0.484 · nDCG@10 0.459
              content F1 0.508 · QA 1.0 · 81 с медиана на тему
Live-демо: 52 с реального экрана; озвученный монтаж: 1:55
```

---

## 7. Что честно не сделано

- выборка не расширена до 100 абстрактов и трёх seed;
- живой поиск через API не измерен: controlled E2E использует BM25 по SciERC;
- ранжирование не откалибровано эмпирически;
- полный `create` с живым API не записан на видео (вместо него live-демо
  CLI/vault/тестов/верификатора и офлайн mock-пайплайн).

Причины и компенсация описаны в разделах 6.9 и 7 отчёта. Эти ограничения
не влияют на итоговую цель проекта, но ограничивают силу выводов о качестве.

---

## 8. Воспроизведение сборки документов

```bash
python docs/kp3/make_assets.py
python docs/kp3/make_slides_kp3.py
python docs/kp3/make_report_pdf.py
```

Для перезаписи live-демо (нужен ffmpeg из imageio-ffmpeg):

```bash
python docs/kp3/make_live_video.py
```

Требуется LibreOffice для конвертации PPTX → PDF и DOCX → PDF.
