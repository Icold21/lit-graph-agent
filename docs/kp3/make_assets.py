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
import re
import sys
import textwrap
from pathlib import Path
from typing import Dict, List, Tuple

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
E2E_RESULTS = ROOT / "benchmarks" / "e2e" / "results"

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
PAPER = "#f6f6f4"
BORDER = "#cbd5e1"


# ------------------------------------------------------------------ primitives
def box(ax, x, y, w, h, title, lines, color, title_size=11, body_size=8.4, spacing=0.038):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.02",
            linewidth=1.2, edgecolor=color, facecolor="white", zorder=2,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (x, y + h - 0.06), w, 0.06, boxstyle="round,pad=0.006,rounding_size=0.02",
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
    fig, ax = plt.subplots(figsize=(11.0, 5.4), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    cards = [
        ("Lead", ["CLI · config · lifecycle", "LangGraph compilation"], BLUE, 0.69),
        ("Retrieval", ["3 engines · dedup · citations", "PDF · DOI · cache"], TEAL, 0.69),
        ("Prompt", ["validate · synthesize", "concepts · bibliography"], VIOLET, 0.69),
        ("Graph", ["ontology · canonicalization", "vault · _state.json"], GREEN, 0.44),
        ("QA", ["links · frontmatter · duplicates", "orphans · coverage"], RED, 0.44),
        ("Hand-off log", ["one event per node", "sender · action · status"], AMBER, 0.44),
    ]
    for index, (name, lines, color, y) in enumerate(cards):
        x = 0.02 + (index % 3) * 0.3275
        box(
            ax, x, y, 0.305, 0.20, name, lines, color,
            title_size=14.5, body_size=11.8, spacing=0.062,
        )

    ax.add_patch(
        FancyBboxPatch(
            (0.02, 0.285), 0.96, 0.10,
            boxstyle="round,pad=0.008,rounding_size=0.02",
            linewidth=1.2, edgecolor=BORDER, facecolor=PANEL, zorder=2,
        )
    )
    ax.text(
        0.04, 0.358, "ResearchState — shared by every node", fontsize=13, fontweight="bold",
        color=INK, va="center", zorder=3,
    )
    ax.text(
        0.04, 0.317,
        "papers · concepts · edges · activity · search_plan   →   _state.json after every run",
        fontsize=11.5, color=MUTED, va="center", zorder=3,
    )

    bottom = [
        ("LangGraph", ["explicit nodes · edges", "MemorySaver per run"], BLUE),
        ("Obsidian vault", ["Sources/ + Concepts/", "_Overview · .bib"], TEAL),
        ("Quality loop", ["80 tests · CI 3.10–3.13", "SciERC + independent verifier"], RED),
    ]
    for index, (name, lines, color) in enumerate(bottom):
        box(
            ax, 0.02 + index * 0.3275, 0.03, 0.305, 0.20, name, lines, color,
            title_size=14.5, body_size=11.6, spacing=0.07,
        )

    output = ASSETS / "architecture_kp3.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight", facecolor="white", pad_inches=0.05)
    plt.close(fig)
    return output


# --------------------------------------------------------------------- roadmap
def draw_roadmap() -> Path:
    fig, ax = plt.subplots(figsize=(13.2, 5.0), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.02, 0.95, "Roadmap: plan from KP1 vs actual status on 13 December 2026", fontsize=17, fontweight="bold", color=INK)
    ax.text(0.02, 0.905, "Two deviations: the sample was not expanded and live search is not measured; a controlled E2E benchmark was built instead.", fontsize=9.4, color=MUTED)

    stages = [
        ("6 Oct", "MVP", "search + filtering + Obsidian notes", "full vault: sources, concepts, bibliography, synthesis", "DONE", GREEN),
        ("5 Nov", "Modular search", "engine catalog, LLM routing, first metrics", "3 engines + SearchRouter; SciERC v1 = 0.349 exact", "DONE", GREEN),
        ("25 Nov", "Test & stabilize", "ranking calibration, incremental updates", "80 tests, CI matrix, QA agent, safe --update; ranking heuristic", "DONE · caveat", AMBER),
        ("15 Dec", "Final release", "final metrics, demo, documentation", "frozen fixture, CI verifier, LitGraph-E2E, report, deck", "DONE · caveat", AMBER),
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
    """Single-panel chart sized 1:1 for the deck (8.0 x 3.85 in)."""
    _, rows = load_predictions(RESULTS / "scierc_qwen3.5-4b-prompt8.json")
    old_rows = load_predictions(RESULTS / "scierc_qwen3.5-4b.json")[1]
    labels = ["Concepts\nexact", "Concepts\nrelaxed", "Content\nexact", "Content\nrelaxed"]
    keys = ["concepts_all_exact", "concepts_all_relaxed", "concepts_content_exact", "concepts_content_relaxed"]
    values = [micro_f1(rows, key) for key in keys]
    old_values = [micro_f1(old_rows, key) for key in keys]
    lows, highs = zip(*(bootstrap_ci(rows, key, 5000) for key in keys))

    fig, ax = plt.subplots(figsize=(8.0, 3.85), dpi=220)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    x = list(range(len(keys)))
    ax.bar([i - 0.18 for i in x], old_values, width=0.30, color="#cbd5e1", label="prompt v1")
    ax.bar([i + 0.18 for i in x], values, width=0.30, color=[BLUE, TEAL, BLUE, TEAL], label="prompt v2")
    ax.errorbar(x=[i + 0.18 for i in x], y=values,
                yerr=[[v - l for v, l in zip(values, lows)], [h - v for v, h in zip(values, highs)]],
                fmt="none", ecolor=INK, elinewidth=1.6, capsize=5, label="95% CI")
    for i, value, high in zip(x, values, highs):
        ax.text(i + 0.18, high + 0.025, f"{value:.3f}", ha="center", fontsize=11.5, fontweight="bold", color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=11.5)
    ax.set_ylim(0, 0.82)
    ax.set_ylabel("F1", fontsize=11.5)
    ax.tick_params(axis="y", labelsize=11)
    ax.grid(axis="y", color="#e2e8f0")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=10.5, loc="upper left")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout(pad=0.4)
    output = ASSETS / "quality_slide.png"
    fig.savefig(output, facecolor=PAPER)
    plt.close(fig)
    return output


def draw_e2e_slide() -> Path:
    """Stage-level E2E chart sized 1:1 for the deck (8.0 x 3.85 in)."""
    payload = json.loads((E2E_RESULTS / "e2e_qwen2.5-3b.json").read_text(encoding="utf-8"))
    summary = payload["aggregate"]

    labels = [
        "Retrieval P@5",
        "Strong P@5",
        "Retrieval nDCG@10",
        "Extraction content F1",
        "Graph coverage",
        "QA success",
    ]
    values = [
        summary["retrieval"]["p@5"],
        summary["retrieval"]["strong_p@5"],
        summary["retrieval"]["ndcg@10"],
        summary["extraction_content_relaxed"]["f1"],
        summary["graph"]["coverage"],
        summary["success_rate"],
    ]
    colors = [BLUE, BLUE, BLUE, VIOLET, AMBER, GREEN]

    fig, ax = plt.subplots(figsize=(8.0, 3.85), dpi=220)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    y = list(range(len(labels)))[::-1]
    ax.barh(y, values, color=colors, height=0.60)
    for index, value in zip(y, values):
        ax.text(value + 0.018, index, f"{value:.3f}", va="center", fontsize=12.5,
                fontweight="bold", color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=12)
    ax.set_xlim(0, 1.10)
    ax.set_xlabel("score", fontsize=11.5)
    ax.tick_params(axis="x", labelsize=11)
    ax.set_title(
        f"LitGraph-E2E · {summary['scenarios']} тем · 5 статей на тему",
        fontsize=13, fontweight="bold", loc="left",
    )
    ax.grid(axis="x", color="#e2e8f0")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout(pad=0.4)
    output = ASSETS / "e2e_slide.png"
    fig.savefig(output, facecolor=PAPER)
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


def render_terminal(
    text_path: Path,
    output: Path,
    title: str,
    width_chars: int = 100,
    font_size: int = 20,
    line_height: int = 28,
    text: str | None = None,
) -> Path:
    raw = text if text is not None else text_path.read_text(encoding="utf-8")
    cleaned: List[str] = []
    for line in raw.splitlines():
        line = line.rstrip()
        line = "".join(ch if ord(ch) < 0x2600 else " " for ch in line)
        if not line.strip():
            cleaned.append("")
            continue
        cleaned.extend(textwrap.wrap(line, width_chars, replace_whitespace=False, drop_whitespace=False) or [""])

    font = _font(font_size)
    small = _font(14)
    padding = 26
    header = 48
    width = 1040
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


def _verify_excerpt() -> str:
    """Real verifier output, trimmed to the rows that fit on a slide."""
    lines = (EVIDENCE / "verify.txt").read_text(encoding="utf-8").splitlines()
    e2e_lines = [
        line.rstrip()
        for line in lines
        if line.startswith(("E2E topics:", "E2E retrieval", "E2E extraction", "E2E bootstrap"))
    ]
    out = [
        "$ python benchmarks/verify_metrics.py --bootstrap 5000",
        "Papers: 20 · fixture: benchmarks/fixtures/scierc20.json",
        "",
    ]
    section = None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("95% bootstrap"):
            section = "ci"
            out.extend(["", stripped])
            continue
        if stripped.startswith("Paired difference"):
            section = "paired"
            out.extend(["", stripped])
            continue
        if stripped.startswith("PASS:"):
            if e2e_lines:
                out.extend(["", *e2e_lines])
            out.extend(["", stripped])
            continue
        if section and stripped.startswith("concepts_content_relaxed"):
            out.append(line.rstrip())
            section = None
            continue
        if line.startswith(("metric ", "---")):
            out.append(line.rstrip())
        elif re.match(r"^concepts_(all|content)_(exact|relaxed)\s+0\.\d+", line):
            out.append(line.rstrip())
    return "\n".join(out)


def render_terminals() -> List[Path]:
    jobs = [
        ("qa_check.txt", "terminal_qa.png", "litgraph --check --id transformer_circuits"),
        ("team.txt", "terminal_team.png", "litgraph --team"),
        ("tools.txt", "terminal_tools.png", "litgraph --tools"),
    ]
    produced: List[Path] = []
    for source, target, title in jobs:
        path = EVIDENCE / source
        if path.exists():
            produced.append(render_terminal(path, ASSETS / target, title, width_chars=108, font_size=16, line_height=23))
    verify = EVIDENCE / "verify.txt"
    if verify.exists():
        produced.append(
            render_terminal(
                verify,
                ASSETS / "terminal_verify.png",
                "verify_metrics.py — transcript excerpt",
                width_chars=78,
                font_size=20,
                line_height=28,
                text=_verify_excerpt(),
            )
        )
    tests = EVIDENCE / "tests.txt"
    if tests.exists():
        produced.append(
            render_terminal(tests, ASSETS / "terminal_tests.png", "pytest -q", width_chars=100, font_size=20, line_height=28)
        )
    return produced


def draw_graph_hero() -> Path | None:
    """Readable bipartite fragment of the real vault for the prototype slide."""
    import re

    import networkx as nx

    vault = ROOT / "vaults" / "transformer_circuits"
    if not vault.exists():
        return None

    link = re.compile(r"\[\[([^\]\|#]+)")

    def meta(path: Path) -> tuple[str, str]:
        text = path.read_text(encoding="utf-8")
        label = ""
        kind = "source" if path.parent.name == "Sources" else "concept"
        for line in text.splitlines():
            if line.startswith("concept:"):
                label = line.split(":", 1)[1].strip().strip('"')
            elif line.startswith("title:") and not label:
                label = line.split(":", 1)[1].strip().strip('"')
        return label or path.stem, kind

    nodes: Dict[str, tuple[str, str]] = {}
    for folder in ("Sources", "Concepts"):
        for path in (vault / folder).glob("*.md"):
            nodes[path.stem.lower()] = meta(path)

    graph = nx.Graph()
    for folder in ("Sources", "Concepts"):
        for path in (vault / folder).glob("*.md"):
            source = path.stem.lower()
            for target in link.findall(path.read_text(encoding="utf-8")):
                key = target.strip().replace("\\", "/").split("/")[-1].lower()
                if key in nodes and key != source:
                    graph.add_edge(source, key)

    concepts = [
        node for node in graph.nodes
        if nodes[node][1] == "concept" and any(nodes[n][1] == "source" for n in graph.neighbors(node))
    ]
    concepts.sort(key=lambda node: (-graph.degree(node), nodes[node][0]))
    concepts = concepts[:5]
    if len(concepts) < 4:
        return None

    sources = [
        node for node in graph.nodes
        if nodes[node][1] == "source" and any(n in concepts for n in graph.neighbors(node))
    ]
    sources.sort(key=lambda node: (-sum(n in concepts for n in graph.neighbors(node)), nodes[node][0]))
    sources = sources[:6]

    fig, ax = plt.subplots(figsize=(7.0, 4.2), dpi=220)
    fig.patch.set_facecolor("#0b1220")
    ax.set_facecolor("#0b1220")

    def spread(items: list[str], half: float) -> Dict[str, tuple[float, float]]:
        count = len(items)
        step = (2 * half) / max(count - 1, 1)
        return {
            node: (-1.08 if nodes[node][1] == "concept" else 1.05, half - index * step)
            for index, node in enumerate(items)
        }

    positions = {**spread(concepts, 0.86), **spread(sources, 1.04)}
    for source in sources:
        for concept in graph.neighbors(source):
            if concept in positions:
                ax.plot(
                    [positions[concept][0], positions[source][0]],
                    [positions[concept][1], positions[source][1]],
                    color="#3d4d68", linewidth=1.5, alpha=0.75, zorder=1,
                )

    ax.scatter(
        [positions[node][0] for node in concepts],
        [positions[node][1] for node in concepts],
        s=430, color="#2dd4bf", edgecolor="#0b1220", linewidth=2.2, zorder=3,
    )
    ax.scatter(
        [positions[node][0] for node in sources],
        [positions[node][1] for node in sources],
        s=330, color="#60a5fa", edgecolor="#0b1220", linewidth=2.2, zorder=3,
    )

    for node in concepts:
        label = nodes[node][0]
        if len(label) > 17:
            words = label.split()
            line, lines = "", []
            for word in words:
                if len(line) + len(word) > 17:
                    lines.append(line)
                    line = word
                else:
                    line = f"{line} {word}".strip()
            lines.append(line)
            label = "\n".join(lines[:2])
        ax.text(
            positions[node][0] - 0.14, positions[node][1], label,
            color="#e2e8f0", fontsize=11.2, fontweight="bold", ha="right", va="center",
            linespacing=1.1, zorder=4,
        )

    def short_title(title: str) -> str:
        known = {
            "nnterp": "nnterp toolkit",
            "prisma": "Prisma",
            "binary and ternary": "Binary / ternary",
            "induction head": "Induction heads study",
            "fine-tuned vision": "Fine-tuned ViT study",
            "even heads": "Head repair study",
            "towards mechanistic": "Towards mech. interp.",
        }
        lowered = title.lower()
        for key, value in known.items():
            if key in lowered:
                return value
        head = title.split(":")[0].split(" of ")[0].split(" A ")[0].split(" An ")[0]
        return head if len(head) <= 23 else head[:21].rstrip() + "…"

    for node in sources:
        ax.text(
            positions[node][0] + 0.16, positions[node][1], short_title(nodes[node][0]),
            color="#cbd5e1", fontsize=10.2, ha="left", va="center", zorder=4,
        )

    ax.set_xlim(-3.35, 3.35)
    ax.set_ylim(-1.16, 1.16)
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

    output = ASSETS / "vault_graph_hero.png"
    fig.savefig(output, facecolor=fig.get_facecolor(), dpi=220)
    plt.close(fig)

    with Image.open(output) as image:
        image = image.convert("RGBA")
        width, height = image.size
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, height - 1], radius=22, fill=255)
        image.putalpha(mask)
        image.save(output)
    return output


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    print(f"Wrote {draw_architecture()}")
    print(f"Wrote {draw_roadmap()}")
    print(f"Wrote {draw_quality()}")
    print(f"Wrote {draw_quality_slide()}")
    print(f"Wrote {draw_e2e_slide()}")
    graph = draw_graph_hero()
    if graph:
        print(f"Wrote {graph}")
    for path in render_terminals():
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
