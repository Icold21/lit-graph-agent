"""Build the KP3 final-defence deck in the KP1 visual language.

Run from the repository root::

    python docs/kp3/make_slides_kp3.py

Output: docs/kp3/kp3_presentation.pptx (11 slides, 5-minute talk).
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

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
REPO = "github.com/Icold21/lit-graph-agent"


def typeset(slide, x, y, w, h, value, size, color=INK, bold=False, align=PP_ALIGN.LEFT,
         font=FONT, line_spacing=None):
    """Text box with an exact font size (no deck-wide rounding)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    if line_spacing:
        paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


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


def card(slide, x, y, w, h, title, body, accent=TEAL, pale=CARD, title_size=18, body_size=15):
    ui.shadow_card(slide, x, y, w, h, fill=pale, line=accent, radius=0.12)
    typeset(slide, x + 0.22, y + 0.14, w - 0.44, 0.35, title, title_size, accent, True)
    typeset(slide, x + 0.22, y + 0.56, w - 0.44, h - 0.64, body, body_size, MUTED, line_spacing=1.05)


def new_slide(prs, blank):
    slide = prs.slides.add_slide(blank)
    ui.add_background(slide)
    return slide


# --------------------------------------------------------------------- slides
def slide_title(prs, blank):
    slide = new_slide(prs, blank)
    ui.pill(slide, 0.78, 0.62, 4.95, 0.40, "3 · КОНТРОЛЬНАЯ ТОЧКА", PALE_TEAL, TEAL, 11)
    typeset(slide, 0.75, 1.28, 11.8, 1.15, "LitGraphAgent", 74, INK, True, font=FONT_BOLD)
    typeset(
        slide, 0.78, 2.78, 11.2, 1.15,
        "Тема и требования → проверенные источники\n→ граф концептов → библиография",
        25, INK, line_spacing=1.12,
    )
    tags = [("Python 3.10+", TEAL, PALE_TEAL), ("MIT", SOFT, CARD_ALT),
            ("Obsidian", PURPLE, PALE_PURPLE), ("LangGraph", BLUE, PALE_BLUE)]
    x = 0.78
    for text, color, pale in tags:
        width = 0.56 + len(text) * 0.118
        ui.pill(slide, x, 4.28, width, 0.42, text, pale, color, 15)
        x += width + 0.12

    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.78), Inches(5.55), Inches(11.77), Inches(0.025)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()
    ui.no_shadow(line)

    columns = [
        (0.78, 6.5, "РЕПОЗИТОРИЙ", "github.com/Icold21/lit-graph-agent"),
        (7.55, 4.9, "КОМАНДА", "AI-RIdium · №9 · 15 декабря 2026"),
    ]
    for x, width, label, value in columns:
        typeset(slide, x, 5.80, width, 0.25, label, 11.5, SOFT, True)
        typeset(slide, x, 6.10, width, 0.62, value, 14.5, INK, True, line_spacing=1.05)

    ui.footer(slide, 1, FOOT)
    ui.notes(slide, "0:00–0:15. LitGraphAgent превращает тему и требования в готовый Obsidian-граф: источники, концепты, связи и библиографию. Всё локально, в Markdown.")
    return slide


def slide_problem(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Проблема и цель")
    ui.heading(slide, "Статей слишком много,\nа связей между ними нет", 40, y=0.72)

    cards = [
        ("Информационный шум", "Сотни препринтов по теме. Вручную не отличить ключевое от проходного.", TEAL, PALE_TEAL),
        ("Потеря связей", "Найденные статьи нужно связать: кто какой метод использует, где общий концепт.", PURPLE, PALE_PURPLE),
        ("Рутина оформления", "Библиография, цитаты, конспекты и ссылки отнимают дни.", AMBER, PALE_AMBER),
    ]
    for index, (title, body, accent, pale) in enumerate(cards):
        card(slide, 0.75 + index * 4.05, 2.55, 3.82, 1.80, title, body, accent, pale, body_size=16)

    ui.shadow_card(slide, 0.75, 4.55, 11.83, 0.85, fill=PALE_BLUE, line=BLUE, radius=0.10)
    ui.textbox(slide, 1.0, 4.75, 11.3, 0.45,
               "Вход: тема + требования   →   Выход: Sources/ + Concepts/ + библиография + QA",
               18, INK, True)
    ui.shadow_card(slide, 0.75, 5.62, 11.83, 0.85, fill=PALE_TEAL, line=TEAL, radius=0.10)
    ui.textbox(slide, 1.0, 5.82, 11.3, 0.45,
               "Цель: локальный граф смысловых концептов, который можно читать и править руками",
               18, INK, True)
    ui.footer(slide, 2, FOOT)
    ui.notes(slide, "0:15–0:30. Проблема не в отсутствии статей, а в их количестве: шум, потерянные связи и рутина. Пайплайн закрывает все три: тема → проверенные источники → граф → библиография.")
    return slide


def slide_roadmap(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Дорожная карта")
    typeset(slide, 0.75, 0.72, 11.9, 0.8, "План и фактический статус", 40, INK, True, font=FONT_BOLD)

    milestones = [
        ("6 ОКТ", "MVP", "ГОТОВО", GREEN,
         "Поиск, фильтрация,\nObsidian-заметки",
         "Полный vault: источники,\nконцепты, синтез, библиография"),
        ("5 НОЯ", "Модульный поиск", "ГОТОВО", GREEN,
         "Каталог движков,\nLLM-роутинг, метрики",
         "3 движка + SearchRouter,\nSciERC v1: 0.349 exact"),
        ("25 НОЯ", "Стабилизация", "ГОТОВО", GREEN,
         "Ранжирование,\nинкрементальные апдейты",
         "80 тестов, CI, QA-агент,\n--update и ранжирование"),
        ("15 ДЕК", "Финальный релиз", "ГОТОВО", GREEN,
         "Финальные метрики,\nдемо, документация",
         "Фикстура, верификатор,\nLitGraph-E2E, отчёт и доклад"),
    ]

    axis_y = 2.40
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(axis_y), Inches(11.5), Inches(0.045)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()
    ui.no_shadow(line)

    for index, (date, title, status, accent, planned, actual) in enumerate(milestones):
        x = 0.75 + index * 3.00
        center = x + 1.425
        typeset(slide, x, 1.52, 2.85, 0.3, date, 14, accent, True, align=PP_ALIGN.CENTER)
        typeset(slide, x, 1.82, 2.85, 0.38, title, 18, INK, True, align=PP_ALIGN.CENTER, font=FONT_BOLD)

        dot = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(center - 0.15), Inches(axis_y - 0.13), Inches(0.30), Inches(0.30)
        )
        dot.fill.solid()
        dot.fill.fore_color.rgb = accent
        dot.line.color.rgb = WHITE
        dot.line.width = Pt(3)
        ui.no_shadow(dot)

        ui.shadow_card(slide, x, 2.72, 2.85, 2.70, fill=CARD, line=BORDER, radius=0.10)
        pill_width = 0.62 + len(status) * 0.088
        ui.pill(slide, x + 0.18, 2.88, pill_width, 0.34, status, accent, WHITE, 10.5)
        typeset(slide, x + 0.18, 3.36, 2.5, 0.28, "ПЛАН", 12.5, SOFT, True)
        typeset(slide, x + 0.18, 3.64, 2.52, 0.66, planned, 14, MUTED, line_spacing=1.05)
        typeset(slide, x + 0.18, 4.36, 2.5, 0.28, "ФАКТ", 12.5, accent, True)
        typeset(slide, x + 0.18, 4.64, 2.52, 0.72, actual, 14, INK, line_spacing=1.05)

    typeset(
        slide, 0.78, 5.62, 11.8, 0.45,
        "Все четыре вехи закрыты в срок.",
        16, GREEN, True,
    )
    ui.footer(slide, 3, FOOT)
    ui.notes(slide, "0:30–1:05. Путь проекта: от MVP и модульного поиска в КП1–КП2 к стабилизации и финальному релизу. Все четыре вехи закрыты в срок; по ходу курса оркестрация переведена на LangGraph, выбор движков отдан LLM, добавлены QA, CI и два бенчмарка.")
    return slide


def slide_architecture(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Архитектура")
    typeset(slide, 0.75, 0.72, 11.9, 0.8, "Пять агентов, одно состояние", 40, INK, True, font=FONT_BOLD)

    agents = [
        ("Lead", "CLI, конфиг,\nLangGraph, состояние", TEAL, PALE_TEAL),
        ("Retrieval", "3 движка, дедуп,\nцитаты, PDF", BLUE, PALE_BLUE),
        ("Prompt", "валидация, синтез,\nконцепты, библиография", PURPLE, PALE_PURPLE),
        ("Graph", "онтология, wikilinks,\nvault, _state.json", GREEN, PALE_TEAL),
        ("QA", "ссылки, формат,\nдубли, целостность", AMBER, PALE_AMBER),
    ]
    x = 0.75
    for index, (name, body, accent, pale) in enumerate(agents):
        ui.shadow_card(slide, x, 1.75, 2.12, 1.65, fill=pale, line=accent, radius=0.12)
        typeset(slide, x + 0.17, 1.90, 1.8, 0.32, name, 18, accent, True, font=FONT_BOLD)
        typeset(slide, x + 0.17, 2.30, 1.8, 0.95, body, 13.5, MUTED, line_spacing=1.05)
        if index < 4:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.17), Inches(2.46), Inches(0.22), Inches(0.22)
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = BORDER
            arrow.line.fill.background()
            ui.no_shadow(arrow)
        x += 2.42

    ui.shadow_card(slide, 0.75, 3.62, 11.83, 0.86, fill=CARD_ALT, line=BORDER, radius=0.10)
    typeset(slide, 1.0, 3.76, 11.3, 0.32, "ResearchState — общий для всех узлов", 18, INK, True, font=FONT_BOLD)
    typeset(
        slide, 1.0, 4.12, 11.3, 0.28,
        "papers · concepts · edges · activity · search_plan   →   _state.json после каждого запуска",
        13.5, MUTED,
    )

    bottom = [
        ("LangGraph", "явные узлы и условные рёбра,\nMemorySaver на запуск", BLUE, PALE_BLUE),
        ("Obsidian vault", "Sources/ + Concepts/, _Overview,\n_Bibliography и references.bib", PURPLE, PALE_PURPLE),
        ("Качество", "80 тестов, CI 3.10–3.13,\nверификатор метрик", GREEN, CARD_ALT),
    ]
    x = 0.75
    for name, body, accent, pale in bottom:
        ui.shadow_card(slide, x, 4.70, 3.73, 1.24, fill=pale, line=accent, radius=0.12)
        typeset(slide, x + 0.20, 4.84, 3.3, 0.3, name, 18, accent, True, font=FONT_BOLD)
        typeset(slide, x + 0.20, 5.22, 3.33, 0.62, body, 13.5, MUTED, line_spacing=1.05)
        x += 4.01

    typeset(
        slide, 0.75, 6.22, 11.85, 0.45,
        "Бизнес-логика живёт в агентах. Граф маршрутизирует шаги и пишет hand-off в _Agent_Activity.md.",
        14, SOFT,
    )
    ui.footer(slide, 4, FOOT)
    ui.notes(slide, "1:05–1:40. Архитектура — пять ролей: Lead, Retrieval, Prompt, Graph, QA. Общее состояние ResearchState, явные узлы LangGraph, журнал hand-off. Бизнес-логика — в агентах, граф только маршрутизирует.")
    return slide


def slide_prototype(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Работающий прототип")
    typeset(slide, 0.75, 0.72, 11.9, 0.8, "Реальный vault, а не макет", 40, INK, True, font=FONT_BOLD)
    picture(slide, ASSETS / "vault_graph_hero.png", 0.55, 1.58, 7.3, 4.4)

    stats = [("8", "источников", TEAL, PALE_TEAL),
             ("57", "концептов", PURPLE, PALE_PURPLE),
             ("118", "связей", BLUE, PALE_BLUE),
             ("0", "ошибок QA", GREEN, CARD_ALT)]
    for index, (value, label, accent, pale) in enumerate(stats):
        y = 1.58 + index * 1.16
        ui.shadow_card(slide, 8.15, y, 4.42, 1.00, fill=pale, line=accent, radius=0.12)
        typeset(slide, 8.38, y + 0.20, 1.1, 0.55, value, 30, accent, True, font=FONT_BOLD)
        typeset(slide, 9.35, y + 0.36, 3.05, 0.35, label, 15, INK, True)

    typeset(
        slide, 0.75, 6.10, 7.2, 0.55,
        "Фрагмент transformer_circuits: концепты слева, источники справа,\nсвязи взяты из реальных [[wikilinks]].",
        13.5, SOFT, line_spacing=1.1,
    )
    typeset(
        slide, 0.75, 6.68, 7.4, 0.25,
        "litgraph --check --id transformer_circuits  →  0 errors, 0 warnings",
        12.5, INK, True, font="Consolas",
    )
    ui.footer(slide, 5, FOOT)
    ui.notes(slide, "1:40–2:10. Результат — работающий прототип. Это реальный vault: 8 источников, 57 концептов, 118 связей, 0 ошибок QA. Слева — концепты, справа — источники; каждое ребро — реальный [[wikilink]] из заметки.")
    return slide


def slide_quality(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Качество")
    typeset(slide, 0.75, 0.72, 11.9, 0.8, "Качество: полный E2E на 19 темах", 40, INK, True, font=FONT_BOLD)
    picture(slide, ASSETS / "e2e_slide.png", 0.5, 1.62, 8.1, 3.9)

    stats = [("0.484", "P@5 · retrieval", PURPLE, PALE_PURPLE),
             ("0.459", "nDCG@10 · ranking", BLUE, PALE_BLUE),
             ("0.508", "content F1 · extraction", GREEN, CARD_ALT),
             ("1.000", "QA success · 19 из 19", TEAL, PALE_TEAL)]
    for index, (value, label, accent, pale) in enumerate(stats):
        y = 1.62 + index * 0.96
        ui.shadow_card(slide, 8.78, y, 3.8, 0.86, fill=pale, line=accent, radius=0.10)
        typeset(slide, 8.98, y + 0.16, 1.2, 0.45, value, 26, accent, True, font=FONT_BOLD)
        typeset(slide, 10.15, y + 0.30, 2.3, 0.3, label, 13.5, MUTED, True)

    typeset(
        slide, 0.75, 5.58, 11.8, 0.28,
        "19 тем × 5 статей · qwen2.5:3b · seed-абстракт исключён · 190 → 95 → 95 → 46",
        13.5, INK, True,
    )
    typeset(
        slide, 0.75, 5.92, 11.8, 0.28,
        "95% bootstrap CI: P@5 0.400–0.568 · nDCG@10 0.383–0.537 · content F1 0.478–0.540",
        13.5, SOFT,
    )
    typeset(
        slide, 0.75, 6.26, 11.8, 0.28,
        "SciERC, KP2-baseline: exact 0.422 · relaxed 0.583 · content 0.629 · prompt v2 +0.079 [+0.028; +0.130]",
        13, TEAL, True,
    )
    ui.footer(slide, 6, FOOT)
    ui.notes(slide, "2:10–2:50. Метрики и их обоснование. Главный результат — полный E2E на 19 темах × 5 статей: P@5 0.484, nDCG@10 0.459, content F1 0.508, QA 1.0; воронка 190 → 95 → 95 → 46. SciERC на 20 абстрактах остаётся baseline: exact 0.422, relaxed 0.583, content 0.629, прирост промпта +0.079 с CI, не пересекающим ноль.")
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
    ui.textbox(slide, 5.45, 5.30, 7.3, 0.3, "80 тестов · 11 тестов скорера · CI 3.10–3.13",
               14, INK, True)
    ui.textbox(slide, 5.45, 5.70, 7.3, 0.3, "Фикстура и сырые предсказания лежат в репозитории.",
               14, SOFT)
    ui.textbox(slide, 0.78, 6.48, 11.8, 0.3,
               "python benchmarks/verify_metrics.py --bootstrap 5000",
               14, INK, True, font="Consolas")
    ui.footer(slide, 7, FOOT)
    ui.notes(slide, "2:50–3:15. Метрики воспроизводимы: фикстура, сырые предсказания, скорер, независимый верификатор. Все числа пересчитываются без LLM, расхождений нет. Плюс 80 тестов и CI.")
    return slide


def slide_demo(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Демонстрация")
    typeset(slide, 0.75, 0.72, 11.9, 0.8, "Live-демо: реальный запуск проекта", 40, INK, True, font=FONT_BOLD)

    shots = [
        ("demo_live_cli.png", "1 · CLI", "litgraph --version, --team, --check", GREEN),
        ("demo_live_vault.png", "2 · Vault", "файлы transformer_circuits и concept hub", PURPLE),
        ("demo_live_verify.png", "3 · Тесты и метрики", "pytest -q: 80 passed · verify_metrics: PASS", TEAL),
    ]
    for index, (asset, title, caption, accent) in enumerate(shots):
        x = 0.75 + index * 4.03
        ui.shadow_card(slide, x, 1.58, 3.78, 2.20, fill=CARD, line=accent, radius=0.10)
        picture(slide, ASSETS / asset, x + 0.06, 1.63, 3.66, 2.10)
        typeset(slide, x, 3.92, 3.78, 0.30, title, 15, accent, True)
        typeset(slide, x, 4.24, 3.78, 0.32, caption, 12.5, MUTED)

    ui.shadow_card(slide, 0.75, 4.82, 11.83, 1.42, fill=PALE_TEAL, line=TEAL, radius=0.10)
    typeset(
        slide, 1.0, 4.98, 11.3, 0.32,
        "Видео: docs/kp3/video/kp3_demo_live.mp4 (52 с, запись экрана) · kp3_demo.mp4 (1:55, озвучка)",
        16, INK, True,
    )
    typeset(
        slide, 1.0, 5.38, 11.3, 0.32,
        "Команды: litgraph --version / --team / --check → python -m pytest -q → verify_metrics.py --bootstrap 5000",
        13.5, INK, font="Consolas",
    )
    typeset(
        slide, 1.0, 5.78, 11.3, 0.32,
        "Офлайн-демо не требует сети и LLM; полный create на живом API описан в RUNBOOK и остаётся отдельным сценарием.",
        13.5, MUTED,
    )
    ui.footer(slide, 8, FOOT)
    ui.notes(slide, "3:15–3:50. Демонстрация работы проекта: на реальном экране видны CLI, QA vault с 0 ошибок, файлы и concept hub, 80 прошедших тестов и PASS независимого пересчёта метрик. Полный create с живым API не записан и честно указан как отдельный сценарий.")
    return slide


def slide_changes(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Итоги: план и факт")
    ui.heading(slide, "Ожидания и реальность", 40)

    rows = [
        ("SciERC: 100 абстрактов × 3 seed", "20 × 1 seed", "~15 ч на конфигурацию", "фикстура, CI, bootstrap"),
        ("Живой E2E-поиск", "не измерен", "нет qrels по ответам API", "E2E на 19 темах SciERC"),
        ("Видео демонстрации", "записано", "live-экран 52 с + монтаж 1:55", "kp3_demo_live.mp4, kp3_demo.mp4"),
        ("Калибровка ранжирования", "эвристика", "нет эталонного порядка", "--no-elbow, параметры"),
    ]
    headers = ["План", "Факт", "Причина", "Компенсация"]
    shape = slide.shapes.add_table(len(rows) + 1, 4, Inches(0.75), Inches(1.75), Inches(11.83), Inches(3.05))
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
    ui.footer(slide, 9, FOOT)
    ui.notes(slide, "3:50–4:25. Итоги: ожидания и реальность. SciERC-выборка 20 вместо 100, живой API-поиск не измерен — вместо него E2E на 19 темах SciERC, видео записано (live 52 с и монтаж 1:55), ранжирование осталось эвристикой. Причины и компенсация названы: фикстура, CI, E2E и mock-пайплайн. Цель не изменилась.")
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
    ui.textbox(slide, 8.95, 3.44, 3.3, 0.45, "Проверено", 22, GREEN, True, font=FONT_BOLD)
    ui.textbox(slide, 8.95, 4.00, 3.35, 0.80, "19 тем E2E\n80 тестов · 0 ошибок QA", 14, MUTED, line_spacing=1.0)

    ui.shadow_card(slide, 0.75, 5.22, 11.83, 0.90, fill=CARD_ALT, line=BORDER, radius=0.10)
    ui.textbox(slide, 1.0, 5.42, 11.3, 0.5,
               "Сильное: прототип, полный E2E, воспроизводимость. В backlog: живой API и multi-seed.",
               18, INK, True)
    ui.footer(slide, 10, FOOT)
    ui.notes(slide, "4:25–4:45. Команда — пять ролей, у каждого свой модуль, проверяемые коммиты и артефакты. Проверено: E2E на 19 темах, 80 тестов, 0 ошибок QA; живой API и multi-seed — в backlog.")
    return slide


def slide_final(prs, blank):
    slide = new_slide(prs, blank)
    ui.section(slide, "Финал")
    ui.textbox(slide, 0.78, 1.15, 11.8, 0.9, "Спасибо", 56, INK, True, font=FONT_BOLD)
    ui.textbox(slide, 0.78, 2.15, 11.0, 0.6, "Готовы ответить на вопросы.", 18, MUTED)

    items = [
        ("Репозиторий", REPO),
        ("Отчёт", "docs/kp3/KP3_REPORT.md"),
        ("Запуск", "docs/kp3/RUNBOOK.md"),
    ]
    for index, (title, value) in enumerate(items):
        y = 3.05 + index * 0.95
        ui.shadow_card(slide, 0.78, y, 11.8, 0.75, fill=CARD, line=BORDER, radius=0.10)
        ui.textbox(slide, 1.02, y + 0.20, 2.3, 0.35, title, 14, SOFT, True)
        ui.textbox(slide, 3.25, y + 0.18, 9.0, 0.35, value, 18, INK, True)

    ui.textbox(slide, 0.78, 6.05, 11.8, 0.35,
               "Python 3.10+ · MIT · Obsidian-native · 80 tests · SciERC + E2E",
               14, SOFT)
    ui.footer(slide, 11, FOOT)
    ui.notes(slide, "4:45–5:00. Спасибо. Ссылки на репозиторий, отчёт и инструкцию по запуску. Готовы к вопросам.")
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
    slide_demo(prs, blank)
    slide_changes(prs, blank)
    slide_team(prs, blank)
    slide_final(prs, blank)

    prs.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(f"Wrote {build()}")
