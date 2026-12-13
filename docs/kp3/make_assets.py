"""Generate KP3 diagrams and evidence screenshots.

Outputs (docs/kp3/assets):
    architecture_kp3.png   — five agents, state, vault and quality loop
    roadmap_kp3.png        — planned milestones vs actual status
    quality_kp3.png        — F1 with bootstrap CI and prompt-v1 comparison
    terminal_*.png         — screenshots of real CLI / test / verification output

Run from the repository root::

    python docs/kp3/make_assets.py
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path
from typing import List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
EVIDENCE = HERE / "evidence"
RESULTS = ROOT / "benchmarks" / "results"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks.verify_metrics import (  # noqa: E402
    METRICS,
    bootstrap_ci,
    load_predictions,
    micro_f1,
)

INK = "#0f172a"
MUTED = "#475569"
SOFT = "#64748b"
BLUE = "#2563eb"
TEAL = "#0d9488"
AMBER = "#d97706"
VIOLET = "#7c3aed"
RED = "#dc2626"
GREEN = "#059669"
LINE = "#94a3b8"
PANEL = "#f8fafc"
BORDER = "#cbd5e1"


# ------------------------------------------------------------------ primitives
def box(ax, x, y, w, h, title, lines, color, title_size=11, body_size=8.4, spacing=0.038):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
            linewidth=1.2, edgecolor=color, facecolor="white", zorder=2,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (x, y + h - 0.06), w, 0.06, boxstyle="round,pad=0.012,rounding_size=0.02",
            linewidth=0, facecolor=color, alpha=0.12, zorder=3,
        )
    )
    ax.text(x + 0.018, y + h - 0.03, title, fontsize=title_size, fontweight="bold", color=INK, va="center", zorder=4)
    for index, line in enumerate(lines):
        if line:
            ax.text(x + 0.018, y + h - 0.095 - index * spacing, line, fontsize=body_size, color=MUTED, va="top", zorder=4)


def arrow(ax, start, end, color=LINE, width=1.6, style="-|>"):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=13, linewidth=width, color=color, zorder=1))


# ---------------------------------------------------------------- architecture
def draw_architecture() -> Path:
    fig, ax = plt.subplots(figsize=(13.2, 7.4), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.02, 0.965, "LitGraphAgent — architecture (KP3)", fontsize=19, fontweight="bold", color=INK)
    ax.text(
        0.02, 0.925,
        "Five role agents are LangGraph nodes; they share one ResearchState and leave an auditable hand-off log.",
        fontsize=9.6, color=MUTED,
    )

    box(ax, 0.02, 0.60, 0.19, 0.24, "CLI + LeadAIAgent",
        ["litgraph create / update", "--check / --deep / --team", "lifecycle, config,", "LangGraph compilation"], BLUE, body_size=7.9)
    box(ax, 0.02, 0.38, 0.19, 0.16, "Inputs",
        ["topic + requirements", "format + paper quota"], SOFT, body_size=7.9)
    box(ax, 0.02, 0.14, 0.19, 0.17, "External sources",
        ["Semantic Scholar · arXiv", "open web · PDF / DOI"], SOFT, body_size=7.9)

    ax.add_patch(FancyBboxPatch((0.245, 0.12), 0.50, 0.72, boxstyle="round,pad=0.012,rounding_size=0.03",
                                linewidth=1.4, edgecolor=BORDER, facecolor=PANEL, zorder=0))
    ax.text(0.265, 0.805, "LangGraph StateGraph · ResearchState + activity reducer", fontsize=10.6, fontweight="bold", color=INK)
    ax.text(0.265, 0.778, "explicit nodes and conditional edges · MemorySaver per run · activity → _Agent_Activity.md", fontsize=7.8, color=MUTED)

    box(ax, 0.265, 0.52, 0.215, 0.22, "RetrievalAgent",
        ["plan_request", "choose_engines (LLM)", "finalize_plan", "search · dedup · citations · PDF"], TEAL, title_size=9.6, body_size=7.5, spacing=0.032)
    box(ax, 0.505, 0.52, 0.215, 0.22, "PromptAgent",
        ["validate (topic + criteria)", "synthesize · ground_concepts", "define_concepts", "bibliography · typed links · overview"], VIOLET, title_size=9.6, body_size=7.5, spacing=0.032)
    box(ax, 0.265, 0.25, 0.215, 0.22, "GraphAgent",
        ["rebuild_graph", "canonicalize concepts", "flush vault + _state.json", "bidirectional [[wikilinks]]"], AMBER, title_size=9.6, body_size=7.5, spacing=0.032)
    box(ax, 0.505, 0.25, 0.215, 0.22, "EvaluationAgent",
        ["audit vault", "check_state", "links · frontmatter · duplicates", "orphans · coverage"], RED, title_size=9.6, body_size=7.5, spacing=0.032)
    box(ax, 0.265, 0.12, 0.455, 0.105, "Hand-off log",
        ["one event per node: sender, recipient, action, status, duration"], BLUE, title_size=8.5, body_size=7.4, spacing=0.03)

    box(ax, 0.78, 0.62, 0.20, 0.24, "Obsidian vault",
        ["Sources/ + Concepts/", "_Overview_Synthesis.md", "_Bibliography.md + .bib", "graph preset, no dangling links"], TEAL, body_size=7.8)
    box(ax, 0.78, 0.38, 0.20, 0.19, "Durable state",
        ["_state.json (atomic write)", "incremental --update", "search_plan provenance"], AMBER, body_size=7.8)
    box(ax, 0.78, 0.14, 0.20, 0.19, "Quality loop",
        ["59 tests · CI 3.10–3.13", "SciERC + frozen fixture", "independent metric verifier"], RED, body_size=7.8)

    arrow(ax, (0.21, 0.66), (0.245, 0.66), color=BLUE, width=2)
    arrow(ax, (0.21, 0.46), (0.245, 0.58), color=SOFT, width=1.2, style="<|-|>")
    arrow(ax, (0.745, 0.74), (0.78, 0.74), color=TEAL, width=2)
    arrow(ax, (0.745, 0.475), (0.78, 0.475), color=AMBER, width=2)
    arrow(ax, (0.745, 0.235), (0.78, 0.235), color=RED, width=2)

    output = ASSETS / "architecture_kp3.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    with Image.open(output) as image:
        width, height = image.size
        image.crop((0, int(height * 0.105), width, height)).save(ASSETS / "architecture_slide.png")
    return output


# --------------------------------------------------------------------- roadmap
def draw_roadmap() -> Path:
    fig, ax = plt.subplots(figsize=(13.2, 5.0), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.02, 0.95, "Roadmap: plan from KP1 vs actual status on 13 December 2026", fontsize=17, fontweight="bold", color=INK)
    ax.text(0.02, 0.905, "Two deviations are shown explicitly: the evaluation sample was not expanded, and the search-quality benchmark was not built.", fontsize=9.4, color=MUTED)

    stages = [
        ("6 Oct", "MVP", "search + filtering + Obsidian notes", "full vault: sources, concepts, bibliography, synthesis", "DONE", GREEN),
        ("5 Nov", "Modular search", "engine catalog, LLM routing, first metrics", "3 engines + SearchRouter; SciERC v1 = 0.349 exact", "DONE", GREEN),
        ("25 Nov", "Test & stabilize", "ranking calibration, incremental updates", "59 tests, CI matrix, QA agent, safe --update; ranking heuristic", "DONE · caveat", AMBER),
        ("15 Dec", "Final release", "final metrics, demo, documentation", "frozen fixture, CI verifier, report, deck, screenshots", "DONE · caveat", AMBER),
    ]

    xs = [0.145, 0.385, 0.625, 0.865]
    ax.plot([0.04, 0.96], [0.57, 0.57], color=BORDER, linewidth=4, zorder=1, solid_capstyle="round")
    for x, (date, title, planned, actual, status, color) in zip(xs, stages):
        ax.scatter([x], [0.57], s=210, color=color, zorder=3, edgecolor="white", linewidth=2.5)
        ax.text(x, 0.80, title, ha="center", fontsize=12, fontweight="bold", color=color)
        ax.text(x, 0.72, date, ha="center", fontsize=10.5, fontweight="bold", color=INK)
        ax.text(x, 0.645, status, ha="center", fontsize=7.8, color=color, fontweight="bold")
        ax.text(x, 0.48, "PLANNED", ha="center", fontsize=7.4, color=SOFT, fontweight="bold")
        ax.text(x, 0.435, textwrap.fill(planned, 32), ha="center", va="top", fontsize=8.2, color=MUTED, linespacing=1.4)
        ax.text(x, 0.285, "ACTUAL", ha="center", fontsize=7.4, color=SOFT, fontweight="bold")
        ax.text(x, 0.24, textwrap.fill(actual, 32), ha="center", va="top", fontsize=8.2, color=INK, linespacing=1.4)

    ax.text(0.02, 0.06, "", fontsize=8.2, color=SOFT)

    output = ASSETS / "roadmap_kp3.png"
    fig.savefig(output, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    with Image.open(output) as image:
        width, height = image.size
        image.crop((0, int(height * 0.14), width, int(height * 0.98))).save(ASSETS / "roadmap_slide.png")
    return output


# --------------------------------------------------------------------- quality
def draw_quality() -> Path:
    _, rows = load_predictions(RESULTS / "scierc_qwen3.5-4b-prompt8.json")
    old_rows = load_predictions(RESULTS / "scierc_qwen3.5-4b.json")[1]
    labels = ["Concepts\nexact", "Concepts\nrelaxed", "Content\nexact", "Content\nrelaxed"]
    keys = ["concepts_all_exact", "concepts_all_relaxed", "concepts_content_exact", "concepts_content_relaxed"]

    values = [micro_f1(rows, key) for key in keys]
    lows, highs = zip(*(bootstrap_ci(rows, key, 5000) for key in keys))
    old_values = [micro_f1(old_rows, key) for key in keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.55, 1]})

    y = list(range(len(keys)))[::-1]
    ax1.barh([i + 0.12 for i in y], values, height=0.42, color=[BLUE, TEAL, BLUE, TEAL], alpha=0.9, label="prompt v2")
    ax1.errorbar(values, [i + 0.12 for i in y], xerr=[ [v - l for v, l in zip(values, lows)], [h - v for v, h in zip(values, highs)] ],
                 fmt="none", ecolor=INK, elinewidth=1.6, capsize=5, label="95% bootstrap CI")
    ax1.barh([i - 0.30 for i in y], old_values, height=0.28, color=SOFT, alpha=0.45, label="prompt v1")
    for i, value, high in zip(y, values, highs):
        ax1.text(high + 0.012, i + 0.12, f"{value:.3f}", va="center", fontsize=9.5, color=INK, fontweight="bold")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.5)
    ax1.set_xlim(0, 0.86)
    ax1.set_xlabel("F1", fontsize=10)
    ax1.set_title("SciERC, qwen3.5:4b, 20 abstracts", fontsize=12, fontweight="bold", loc="left")
    ax1.grid(axis="x", color="#e2e8f0")
    ax1.legend(frameon=False, fontsize=8.4, loc="lower right")
    ax1.set_axisbelow(True)

    diffs = [v - o for v, o in zip(values, old_values)]
    lows_d, highs_d = zip(*(paired for paired in (
        _paired_ci(rows, old_rows, key) for key in keys
    )))
    ax2.axvline(0, color=INK, linewidth=1)
    ax2.errorbar(diffs, y, xerr=[[d - l for d, l in zip(diffs, lows_d)], [h - d for d, h in zip(diffs, highs_d)]],
                 fmt="o", color=GREEN, ecolor=GREEN, elinewidth=2, capsize=5, markersize=7)
    for i, diff in zip(y, diffs):
        ax2.text(diff, i + 0.22, f"{diff:+.3f}", ha="center", fontsize=9, color=INK)
    ax2.set_yticks(y)
    ax2.set_yticklabels(["exact", "relaxed", "content\nexact", "content\nrelaxed"], fontsize=9)
    ax2.set_xlim(-0.05, 0.20)
    ax2.set_xlabel("F1(prompt v2) − F1(prompt v1)", fontsize=9.5)
    ax2.set_title("Prompt v2 gain with paired 95% CI", fontsize=12, fontweight="bold", loc="left")
    ax2.grid(axis="x", color="#e2e8f0")
    ax2.set_axisbelow(True)

    fig.tight_layout()
    output = ASSETS / "quality_kp3.png"
    fig.savefig(output, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output


def draw_quality_slide() -> Path:
    """Single-panel chart for the 4-minute deck."""
    _, rows = load_predictions(RESULTS / "scierc_qwen3.5-4b-prompt8.json")
    old_rows = load_predictions(RESULTS / "scierc_qwen3.5-4b.json")[1]
    labels = ["Concepts\nexact", "Concepts\nrelaxed", "Content\nexact", "Content\nrelaxed"]
    keys = ["concepts_all_exact", "concepts_all_relaxed", "concepts_content_exact", "concepts_content_relaxed"]
    values = [micro_f1(rows, key) for key in keys]
    old_values = [micro_f1(old_rows, key) for key in keys]
    lows, highs = zip(*(bootstrap_ci(rows, key, 5000) for key in keys))

    fig, ax = plt.subplots(figsize=(11.2, 4.9), dpi=200)
    x = list(range(len(keys)))
    ax.bar([i - 0.19 for i in x], old_values, width=0.34, color="#cbd5e1", label="prompt v1")
    ax.bar([i + 0.19 for i in x], values, width=0.34, color=[BLUE, TEAL, BLUE, TEAL], label="prompt v2")
    ax.errorbar(x=[i + 0.19 for i in x], y=values,
                yerr=[[v - l for v, l in zip(values, lows)], [h - v for v, h in zip(values, highs)]],
                fmt="none", ecolor=INK, elinewidth=1.8, capsize=6, label="95% bootstrap CI")
    for i, value, high in zip(x, values, highs):
        ax.text(i + 0.19, high + 0.025, f"{value:.3f}", ha="center", fontsize=15, fontweight="bold", color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=15)
    ax.set_ylim(0, 0.82)
    ax.set_ylabel("F1", fontsize=14)
    ax.tick_params(axis="y", labelsize=13)
    ax.grid(axis="y", color="#e2e8f0")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=13, loc="upper left", ncol=3)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    output = ASSETS / "quality_slide.png"
    fig.savefig(output, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output


def _paired_ci(new_rows, old_rows, key, samples=5000) -> Tuple[float, float]:
    from benchmarks.verify_metrics import paired_difference_ci

    return paired_difference_ci(new_rows, old_rows, key, samples)


# ------------------------------------------------------------------- terminal
def _font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("consola.ttf", "CascadiaMono.ttf", "DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_terminal(text_path: Path, output: Path, title: str, width_chars: int = 118) -> Path:
    text = text_path.read_text(encoding="utf-8")
    cleaned: List[str] = []
    for line in text.splitlines():
        line = line.rstrip()
        line = "".join(ch if ord(ch) < 0x2600 else " " for ch in line)
        if not line.strip():
            cleaned.append("")
            continue
        cleaned.extend(textwrap.wrap(line, width_chars, replace_whitespace=False, drop_whitespace=False) or [""])

    font = _font(17)
    small = _font(14)
    line_height = 24
    padding = 26
    header = 48
    width = 1000
    height = header + padding * 2 + line_height * len(cleaned)
    image = Image.new("RGB", (width, height), "#0d1117")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, header], fill="#161b22")
    for index, color in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        draw.ellipse([18 + index * 22, 17, 30 + index * 22, 29], fill=color)
    draw.text((100, 14), title, font=small, fill="#8b949e")
    y = header + padding
    for line in cleaned:
        color = "#c9d1d9"
        if line.strip().startswith(("PASS", "OK")) or "0 errors" in line:
            color = "#3fb950"
        elif "MISMATCH" in line or "FAIL" in line:
            color = "#f85149"
        draw.text((padding, y), line, font=font, fill=color)
        y += line_height
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)
    return output


def render_terminals() -> List[Path]:
    jobs = [
        ("qa_check.txt", "terminal_qa.png", "litgraph --check --id transformer_circuits"),
        ("team.txt", "terminal_team.png", "litgraph --team"),
        ("tools.txt", "terminal_tools.png", "litgraph --tools"),
        ("verify.txt", "terminal_verify.png", "python benchmarks/verify_metrics.py --bootstrap 5000"),
        ("tests.txt", "terminal_tests.png", "pytest -q"),
    ]
    produced: List[Path] = []
    for source, target, title in jobs:
        path = EVIDENCE / source
        if path.exists():
            produced.append(render_terminal(path, ASSETS / target, title))
    return produced


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    print(f"Wrote {draw_architecture()}")
    print(f"Wrote {draw_roadmap()}")
    print(f"Wrote {draw_quality()}")
    print(f"Wrote {draw_quality_slide()}")
    for path in render_terminals():
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
