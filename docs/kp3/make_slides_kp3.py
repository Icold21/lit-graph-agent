"""Build the KP3 final-defence deck in the KP1 visual language.

Run from the repository root::

    python docs/kp3/make_slides_kp3.py

Output: docs/kp3/kp3_presentation.pptx (10 slides, 4-minute talk).
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUTPUT = HERE / "kp3_presentation.pptx"

sys.path.insert(0, str(HERE.parent / "kp2"))
import make_slides_kp1_style as ui  # noqa: E402

INK = ui.INK
MUTED = ui.MUTED
SOFT = ui.SOFT
CARD = ui.CARD
CARD_ALT = ui.CARD_ALT
BORDER = ui.BORDER
TEAL = ui.TEAL
GREEN = ui.GREEN
PURPLE = ui.PURPLE
BLUE = ui.BLUE
AMBER = ui.AMBER
RED = ui.RED
WHITE = ui.WHITE
PALE_TEAL = ui.PALE_TEAL
PALE_BLUE = ui.PALE_BLUE
PALE_PURPLE = ui.PALE_PURPLE
PALE_AMBER = ui.PALE_AMBER
PALE_RED = ui.PALE_RED
FONT = ui.FONT
FONT_BOLD = ui.FONT_BOLD

FOOT = "LitGraphAgent · КП3 · декабрь 2026"


def picture(slide, path: Path, x: float, y: float, max_w: float, max_h: float) -> None:
    with Image.open(path) as image:
        ratio = image.width / image.height
    width, height = max_w, max_w / ratio
    if height > max_h:
        height, width = max_h, max_h * ratio
    slide.shapes.add_picture(
        str(path),
        Inches(x + (max_w - width) / 2),
        Inches(y + (max_h - height) / 2),
        Inches(width),
        Inches(height),
    )


def card(slide, x, y, w, h, title, body, accent=TEAL, pale=CARD, title_size=18, body_size=14):
    ui.shadow_card(slide, x, y, w, h, fill=pale, line=accent, radius=0.12)
    ui.textbox(slide, x + 0.22, y + 0.14, w - 0.44, 0.35, title, title_size, accent, True)
    ui.textbox(slide, x + 0.22, y + 0.55, w - 0.44, h - 0.65, body, body_size, MUTED, line_spacing=1.05)


def new_slide(prs, blank):
    slide = prs.slides.add_slide(blank)
    ui.add_background(slide)
    return slide


# --------------------------------------------------------------------- slides
def slide_title(prs, blank):
    slide = new_slide(prs, blank)
    ui.pill(slide, 0.75, 0.45, 4.95, 0.38, "3 · КОНТРОЛЬНАЯ ТОЧКА", PALE_TEAL, TEAL, 10.5)
    ui.textbox(slide, 0.75, 1.05, 7.2, 0.85, "LitGraphAgent", 56, INK, True, font=FONT_BOLD)
    ui.textbox(
        slide, 0.78, 2.02, 6.6, 1.15,
        "Тема и требования → проверенные источники\n→ граф концептов → библиография",
        18, INK, line_spacing=1.12,
    )
    tags = [("Python 3.10+", TEAL, PALE_TEAL), ("MIT", SOFT, CARD_ALT),
            ("Obsidian", PURPLE, PALE_PURPLE), ("LangGraph", BLUE, PALE_BLUE)]
    x = 0.78
    for text, color, pale in tags:
        width = 0.5 + len(text) * 0.115
        ui.pill(slide, x, 3.30, width, 0.36, text, pale, color, 14)
        x += width + 0.10

    ui.shadow_card(slide, 0.78, 4.02, 6.35, 0.52, fill=CARD, line=BORDER, radius=0.16)
    ui.textbox(slide, 1.0, 4.13, 5.9, 0.3, "github.com/Icold21/LitGraphAgent", 14, INK, True)
    ui.textbox(slide, 0.78, 4.82, 6.6, 0.3, "Команда AI-RIldium · КП3 · 15 декабря 2026", 14, SOFT, True)
    ui.textbox(slide, 0.78, 5.18, 6.6, 0.3, "4 минуты доклада · 1 минута вопросов", 14, SOFT)

    stats = [("57", "концептов в реальном vault", TEAL, PALE_TEAL),
             ("118", "связей из [[wikilinks]]", PURPLE, PALE_PURPLE),
             ("0", "ошибок QA", GREEN, CARD_ALT)]
    for index, (value, label, accent, pale) in enumerate(stats):
        y = 1.55 + index * 1.42
        ui.shadow_card(slide, 8.55, y, 4.02, 1.18, fill=pale, line=accent, radius=0.12)
        ui.textbox(slide, 8.78, y + 0.12, 1.2, 0.55, value, 30, accent, True, font=FONT_BOLD)
        ui.textbox(slide, 9.85, y + 0.28, 2.55, 0.7, label, 14, MUTED, line_spacing=1.0)

    ui.textbox(slide, 8.55, 5.85, 4.05, 0.7, "Не чат-ответ,\nа локальная база знаний.", 18, INK, True, line_spacing=1.05)
    ui.footer(slide, 1, FOOT)
    ui.notes(slide, "0:00–0:15. LitGraphAgent превращает тему в готовый Obsidian-граф: источники, концепты, связи и библиографию. Всё локально, в Markdown.")
    return slide


def slide_problem(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Проблема и цель")
    ui.heading(slide, "Статей слишком много,\nа связей между ними нет", 40, y=0.72)

    cards = [
        ("Информационный шум", "Сотни препринтов по теме. Вручную не просмотреть и не отличить ключевое от проходного.", TEAL, PALE_TEAL),
        ("Потеря связей", "Даже найденные статьи нужно связать: кто какой метод использует, где общий концепт.", PURPLE, PALE_PURPLE),
        ("Рутина оформления", "Библиография, цитаты, конспекты и ссылки отнимают дни.", AMBER, PALE_AMBER),
    ]
    for index, (title, body, accent, pale) in enumerate(cards):
        card(slide, 0.75 + index * 4.05, 2.55, 3.82, 1.80, title, body, accent, pale)

    ui.shadow_card(slide, 0.75, 4.55, 11.83, 0.85, fill=PALE_BLUE, line=BLUE, radius=0.10)
    ui.textbox(slide, 1.0, 4.75, 11.3, 0.45,
               "Вход: тема + требования   →   Выход: Sources/ + Concepts/ + библиография + QA",
               18, INK, True)
    ui.shadow_card(slide, 0.75, 5.62, 11.83, 0.85, fill=PALE_TEAL, line=TEAL, radius=0.10)
    ui.textbox(slide, 1.0, 5.82, 11.3, 0.45,
               "Цель: локальный граф смысловых концептов, который можно читать и править руками",
               18, INK, True)
    ui.footer(slide, 2, FOOT)
    ui.notes(slide, "0:15–0:40. Проблема не в отсутствии статей, а в их количестве: шум, потерянные связи и рутина. Пайплайн закрывает всё три: тема → проверенные источники → граф → библиография.")
    return slide


def slide_roadmap(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Дорожная карта")
    ui.heading(slide, "План и фактический статус", 40)
    picture(slide, ASSETS / "roadmap_slide.png", 0.55, 1.55, 12.2, 4.55)
    ui.textbox(
        slide, 0.78, 6.25, 11.8, 0.55,
        "2 отклонения: 20 абстрактов вместо 100 и живой E2E-поиск не измерен. Компенсация — фикстура, CI, controlled-бенчмарк.",
        14, SOFT, line_spacing=1.05,
    )
    ui.footer(slide, 3, FOOT)
    ui.notes(slide, "0:40–1:10. Все четыре вехи закрыты. Два отклонения: выборка 20 вместо 100 и нет end-to-end метрики поиска. Причины — время и отсутствие qrels; что сделали вместо — фикстура, CI, bootstrap.")
    return slide


def slide_architecture(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Архитектура")
    ui.heading(slide, "Пять агентов, одно состояние", 40)
    picture(slide, ASSETS / "architecture_slide.png", 1.45, 1.62, 10.4, 4.88)
    ui.textbox(
        slide, 0.78, 6.52, 11.8, 0.35,
        "LangGraph маршрутизирует; бизнес-логика — в агентах; каждый шаг — событие в _Agent_Activity.md.",
        14, SOFT,
    )
    ui.footer(slide, 4, FOOT)
    ui.notes(slide, "1:10–1:40. Пять ролей: Lead, Retrieval, Prompt, Graph, QA. Общее состояние ResearchState, явные узлы LangGraph, журнал hand-off. LangGraph не содержит бизнес-логику.")
    return slide


def slide_prototype(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Работающий прототип")
    ui.heading(slide, "Реальный vault, а не макет", 40)
    picture(slide, HERE.parent / "kp2" / "assets" / "obsidian_graph_example.png", 0.55, 1.72, 7.0, 4.55)

    stats = [("8", "источников", TEAL, PALE_TEAL),
             ("57", "концептов", PURPLE, PALE_PURPLE),
             ("118", "связей", BLUE, PALE_BLUE),
             ("0", "ошибок QA", GREEN, CARD_ALT)]
    for index, (value, label, accent, pale) in enumerate(stats):
        y = 1.72 + index * 1.12
        ui.shadow_card(slide, 7.95, y, 4.62, 0.98, fill=pale, line=accent, radius=0.12)
        ui.textbox(slide, 8.18, y + 0.12, 0.9, 0.5, value, 30, accent, True, font=FONT_BOLD)
        ui.textbox(slide, 9.05, y + 0.30, 3.3, 0.4, label, 18, INK, True)

    ui.textbox(slide, 0.78, 6.40, 11.8, 0.3,
               "litgraph --check --id transformer_circuits  →  0 errors, 0 warnings",
               14, INK, True)
    ui.footer(slide, 5, FOOT)
    ui.notes(slide, "1:40–2:10. Это реальный vault: 8 источников, 57 концептов, 118 связей, 0 ошибок QA. Граф построен из [[wikilinks]], concept hubs содержат определения и обратные ссылки.")
    return slide


def slide_quality(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Качество")
    ui.heading(slide, "4 среза и честный интервал", 40)
    picture(slide, ASSETS / "quality_slide.png", 0.55, 1.75, 8.0, 3.85)

    stats = [("0.422", "exact", BLUE, PALE_BLUE),
             ("0.583", "relaxed", TEAL, PALE_TEAL),
             ("0.629", "content relaxed", GREEN, PALE_TEAL)]
    for index, (value, label, accent, pale) in enumerate(stats):
        y = 1.72 + index * 1.22
        ui.shadow_card(slide, 8.85, y, 3.72, 1.06, fill=pale, line=accent, radius=0.12)
        ui.textbox(slide, 9.05, y + 0.10, 2.0, 0.5, value, 30, accent, True, font=FONT_BOLD)
        ui.textbox(slide, 9.05, y + 0.64, 3.2, 0.3, label, 14, MUTED, True)

    ui.textbox(slide, 0.78, 5.85, 11.8, 0.3,
               "95% CI content relaxed: 0.557–0.702 · 20 абстрактов · seed 42 · qwen3.5:4b · 0 падений",
               14, SOFT)
    ui.textbox(slide, 0.78, 6.25, 11.8, 0.3,
               "Prompt v1 → v2: +0.079 [+0.028; +0.130] · baseline 3B: 0.512",
               14, INK, True)
    ui.textbox(slide, 0.78, 6.58, 11.8, 0.3,
               "LitGraph-E2E: 19 тем · P@5 0.484 · nDCG@10 0.459 · content F1 0.508 · QA 1.0",
               14, TEAL, True)
    ui.footer(slide, 6, FOOT)
    ui.notes(slide, "2:10–2:45. SciERC: 20 абстрактов, seed 42. Exact 0.422, relaxed 0.583, content relaxed 0.629. Прирост промпта +0.079, интервал не пересекает ноль. Но CI широкий: 0.557–0.702.")
    return slide


def slide_repro(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Воспроизводимость")
    ui.heading(slide, "Метрики пересчитываются без LLM", 40)

    steps = [
        ("1 · Фикстура", "20 абстрактов + gold-разметка"),
        ("2 · Предсказания", "сырые JSON по каждой статье"),
        ("3 · Скорер", "exact / relaxed / content, micro"),
        ("4 · Верификатор", "независимый пересчёт всех чисел"),
        ("5 · PASS", "расхождений нет, exit code 0"),
    ]
    for index, (title, body) in enumerate(steps):
        y = 1.58 + index * 0.95
        accent = GREEN if index == 4 else TEAL
        ui.shadow_card(slide, 0.75, y, 4.45, 0.86, fill=CARD, line=accent, radius=0.10)
        ui.textbox(slide, 0.95, y + 0.10, 4.1, 0.3, title, 14, accent, True)
        ui.textbox(slide, 0.95, y + 0.44, 4.1, 0.32, body, 14, MUTED)

    picture(slide, ASSETS / "terminal_verify.png", 5.45, 1.58, 7.3, 3.55)
    ui.textbox(slide, 5.45, 5.30, 7.3, 0.3, "79 тестов · 11 тестов скорера · CI 3.10–3.13",
               14, INK, True)
    ui.textbox(slide, 5.45, 5.70, 7.3, 0.3, "Фикстура и сырые предсказания лежат в репозитории.",
               14, SOFT)
    ui.textbox(slide, 0.78, 6.48, 11.8, 0.3,
               "python benchmarks/verify_metrics.py --bootstrap 5000",
               14, INK, True, font="Consolas")
    ui.footer(slide, 7, FOOT)
    ui.notes(slide, "2:45–3:10. Метрики не нарисованы: фикстура, сырые предсказания, скорер, верификатор. Все числа пересчитываются без LLM, расхождений нет. Плюс 79 тестов и CI.")
    return slide


def slide_changes(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Изменения плана")
    ui.heading(slide, "Что изменилось и чего нет", 40)

    rows = [
        ("100 абстрактов × 3 seed", "20 × 1 seed", "~15 ч на конфигурацию", "фикстура, CI, bootstrap"),
        ("Живой E2E-поиск", "не измерен", "нет qrels по ответам API", "controlled E2E на SciERC"),
        ("Видео демонстрации", "скриншоты", "сеть и локальная LLM", "mock-пайплайн"),
        ("Калибровка ранжирования", "эвристика", "нет эталонного порядка", "--no-elbow, параметры"),
    ]
    headers = ["План", "Факт", "Причина", "Компенсация"]
    shape = slide.shapes.add_table(len(rows) + 1, 4, Inches(0.75), Inches(1.75), Inches(11.83), Inches(3.55))
    table = shape.table
    for index, width in enumerate([3.35, 2.55, 3.05, 2.88]):
        table.columns[index].width = Inches(width)
    for col, value in enumerate(headers):
        cell = table.cell(0, col)
        cell.text = value
    for row_index, row in enumerate(rows, start=1):
        for col, value in enumerate(row):
            table.cell(row_index, col).text = value
    for row_index in range(len(rows) + 1):
        for col in range(4):
            cell = table.cell(row_index, col)
            cell.margin_left = Inches(0.10)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            paragraph = cell.text_frame.paragraphs[0]
            for run in paragraph.runs:
                run.font.name = FONT
                run.font.size = ui.Pt(14)
                run.font.bold = row_index == 0 or col == 0
                run.font.color.rgb = WHITE if row_index == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = TEAL if row_index == 0 else (CARD if row_index % 2 else CARD_ALT)
    ui.no_shadow(shape)

    ui.shadow_card(slide, 0.75, 5.62, 11.83, 0.72, fill=PALE_AMBER, line=AMBER, radius=0.10)
    ui.textbox(slide, 1.0, 5.80, 11.3, 0.4,
               "Итоговая цель не изменилась: тема → проверенные источники → граф → библиография.",
               18, INK, True)
    ui.footer(slide, 8, FOOT)
    ui.notes(slide, "3:10–3:35. Честно: выборка 20 вместо 100, живой API-поиск не измерен — вместо него controlled LitGraph-E2E, видео заменено скриншотами, ранжирование — эвристика. Причины названы, компенсация — фикстура, CI, controlled-бенчмарк и mock-пайплайн. Цель не изменилась.")
    return slide


def slide_team(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Команда")
    ui.heading(slide, "Зоны и вклад", 40)

    people = [
        ("Иван", "Lead AI Engineer", "LangGraph, CLI, состояние, интеграция", BLUE, PALE_BLUE),
        ("Вадим", "Graph Engineer", "Онтология, каноникализация, wikilinks", AMBER, PALE_AMBER),
        ("Нодар", "Data / IR Engineer", "arXiv, S2, web, дедуп, ранжирование", TEAL, PALE_TEAL),
        ("Давид", "QA / Evaluation", "Тесты, CI, SciERC, верификатор метрик", RED, PALE_RED),
        ("Илья", "LLM Engineer", "Промпты, валидация, синтез, prompt v2", PURPLE, PALE_PURPLE),
    ]
    positions = [(0.75, 1.55), (4.75, 1.55), (8.75, 1.55), (0.75, 3.32), (4.75, 3.32)]
    for (name, role, contribution, accent, pale), (x, y) in zip(people, positions):
        ui.shadow_card(slide, x, y, 3.75, 1.62, fill=pale, line=accent, radius=0.12)
        ui.textbox(slide, x + 0.20, y + 0.12, 3.3, 0.35, name, 18, INK, True)
        ui.textbox(slide, x + 0.20, y + 0.48, 3.3, 0.28, role, 14, accent, True)
        ui.textbox(slide, x + 0.20, y + 0.82, 3.35, 0.72, contribution, 14, MUTED, line_spacing=1.0)

    ui.shadow_card(slide, 8.75, 3.32, 3.75, 1.62, fill=PALE_TEAL, line=GREEN, radius=0.12)
    ui.textbox(slide, 8.95, 3.44, 3.3, 0.5, "8.5 / 10", 30, GREEN, True, font=FONT_BOLD)
    ui.textbox(slide, 8.95, 4.06, 3.35, 0.80, "прототип силён,\nвыборка и API — слабы", 14, MUTED, line_spacing=1.0)

    ui.shadow_card(slide, 0.75, 5.22, 11.83, 0.90, fill=CARD_ALT, line=BORDER, radius=0.10)
    ui.textbox(slide, 1.0, 5.42, 11.3, 0.5,
               "Сильное: прототип, 79 тестов, воспроизводимость. Слабое: выборка, живой поиск, видео.",
               18, INK, True)
    ui.footer(slide, 9, FOOT)
    ui.notes(slide, "3:35–3:55. Пять ролей, у каждого свой модуль и проверяемые артефакты. Самооценка 8.5: сильны прототип и воспроизводимость, слабы выборка и API-поиск.")
    return slide


def slide_final(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Финал")
    ui.textbox(slide, 0.78, 1.15, 11.8, 0.9, "Спасибо", 56, INK, True, font=FONT_BOLD)
    ui.textbox(slide, 0.78, 2.15, 11.0, 0.6, "Готовы ответить на вопросы.", 18, MUTED)

    items = [
        ("Репозиторий", "github.com/Icold21/LitGraphAgent"),
        ("Отчёт", "docs/kp3/KP3_REPORT.md"),
        ("Запуск", "docs/kp3/RUNBOOK.md"),
    ]
    for index, (title, value) in enumerate(items):
        y = 3.05 + index * 0.95
        ui.shadow_card(slide, 0.78, y, 11.8, 0.75, fill=CARD, line=BORDER, radius=0.10)
        ui.textbox(slide, 1.02, y + 0.20, 2.3, 0.35, title, 14, SOFT, True)
        ui.textbox(slide, 3.25, y + 0.18, 9.0, 0.35, value, 18, INK, True)

    ui.textbox(slide, 0.78, 6.05, 11.8, 0.35,
               "Python 3.10+ · MIT · Obsidian-native · 79 tests · SciERC + E2E",
               14, SOFT)
    ui.footer(slide, 10, FOOT)
    ui.notes(slide, "3:55–4:00. Спасибо. Ссылки на репозиторий, отчёт и инструкцию по запуску. Готовы к вопросам.")
    return slide


def build() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(ui.W)
    prs.slide_height = Inches(ui.H)
    blank = prs.slide_layouts[6]

    slide_title(prs, blank)
    slide_problem(prs, blank)
    slide_roadmap(prs, blank)
    slide_architecture(prs, blank)
    slide_prototype(prs, blank)
    slide_quality(prs, blank)
    slide_repro(prs, blank)
    slide_changes(prs, blank)
    slide_team(prs, blank)
    slide_final(prs, blank)

    prs.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(f"Wrote {build()}")
