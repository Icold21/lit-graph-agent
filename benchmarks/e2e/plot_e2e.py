"""Plot the controlled end-to-end benchmark.

Usage::

    python benchmarks/e2e/plot_e2e.py \
        benchmarks/e2e/results/e2e_qwen2.5-3b.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    payload = json.loads(args.result.read_text(encoding="utf-8"))
    summary = payload["aggregate"]
    output = args.output or args.result.with_suffix(".png")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.55, 1]})

    labels = ["Retrieval\nP@5", "Retrieval\nstrong P@5", "Retrieval\nnDCG@10",
              "Selection\nprecision", "Extraction\ncontent F1", "Graph\ncoverage", "QA\nsuccess"]
    values = [
        summary["retrieval"]["p@5"],
        summary["retrieval"]["strong_p@5"],
        summary["retrieval"]["ndcg@10"],
        summary["selection"]["precision"],
        summary["extraction_content_relaxed"]["f1"],
        summary["graph"]["coverage"],
        summary["success_rate"],
    ]
    colors = ["#2563eb", "#2563eb", "#2563eb", "#0d9488", "#7c3aed", "#d97706", "#059669"]
    bars = ax1.bar(range(len(labels)), values, color=colors, width=0.62)
    for bar, value in zip(bars, values):
        ax1.text(bar.get_x() + bar.get_width() / 2, value + 0.02, f"{value:.3f}",
                 ha="center", fontsize=11, fontweight="bold", color="#0f172a")
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylim(0, 1.08)
    ax1.set_ylabel("score", fontsize=10)
    ax1.set_title(
        f"Stage-level metrics ({summary['scenarios']} topics, 5 papers each)",
        fontsize=12,
        fontweight="bold",
        loc="left",
    )
    ax1.grid(axis="y", color="#e2e8f0")
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)

    stages = ["retrieved", "validated", "selected", "relevant\nselected"]
    counts = [
        summary["validation"]["candidates_total"],
        summary["validation"]["valid_total"],
        summary["papers_total"],
        round(summary["papers_total"] * summary["selection"]["precision"]),
    ]
    funnel_colors = ["#94a3b8", "#2563eb", "#0d9488", "#059669"]
    y = list(range(len(stages)))[::-1]
    ax2.barh(y, counts, color=funnel_colors, height=0.55)
    for index, value in zip(y, counts):
        ax2.text(value + 1, index, str(value), va="center", fontsize=11, fontweight="bold", color="#0f172a")
    ax2.set_yticks(y)
    ax2.set_yticklabels(stages, fontsize=10)
    ax2.set_xlim(0, max(counts) * 1.18)
    ax2.set_title("Candidate funnel (all topics)", fontsize=12, fontweight="bold", loc="left")
    ax2.grid(axis="x", color="#e2e8f0")
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)

    fig.tight_layout()
    fig.savefig(output, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
