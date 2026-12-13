"""Recompute committed SciERC metrics from the fixture and raw predictions.

The benchmark itself calls an LLM, so re-running it is slow and stochastic.
This script verifies the *scoring* half independently: it loads the frozen
20-abstract SciERC fixture, replays the predictions stored in a result file and
recomputes every reported metric with :func:`benchmarks.scierc_benchmark.score`.
A mismatch means either the result file or the scorer changed.

Usage::

    python benchmarks/verify_metrics.py
    python benchmarks/verify_metrics.py --bootstrap 5000
    python benchmarks/verify_metrics.py \
        --compare benchmarks/results/scierc_qwen3.5-4b.json
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks.scierc_benchmark import GoldPaper, score  # noqa: E402

DEFAULT_FIXTURE = PROJECT_ROOT / "benchmarks" / "fixtures" / "scierc20.json"
DEFAULT_RESULTS = PROJECT_ROOT / "benchmarks" / "results" / "scierc_qwen3.5-4b-prompt8.json"

METRICS = (
    "concepts_all_exact",
    "concepts_all_relaxed",
    "concepts_content_exact",
    "concepts_content_relaxed",
    "edges_all_exact",
    "edges_all_relaxed",
)

GOLD_KEY = {
    "concepts_all_exact": "gold_entities",
    "concepts_all_relaxed": "gold_entities",
    "concepts_content_exact": "gold_content_entities",
    "concepts_content_relaxed": "gold_content_entities",
    "edges_all_exact": "gold_entities",
    "edges_all_relaxed": "gold_entities",
}

# An edge is the bipartite projection of a concept match, so its per-paper tp
# is stored under the corresponding concept key.
TP_KEY = {
    "concepts_all_exact": "concepts_all_exact",
    "concepts_all_relaxed": "concepts_all_relaxed",
    "concepts_content_exact": "concepts_content_exact",
    "concepts_content_relaxed": "concepts_content_relaxed",
    "edges_all_exact": "concepts_all_exact",
    "edges_all_relaxed": "concepts_all_relaxed",
}

TOLERANCE = 1e-4


def load_fixture(path: Path) -> List[GoldPaper]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    papers: List[GoldPaper] = []
    for item in payload["papers"]:
        papers.append(
            GoldPaper(
                paper_id=item["paper_id"],
                abstract=item["abstract"],
                entities=[(kind, text) for kind, text in item["entities"]],
            )
        )
    return papers


def load_predictions(path: Path) -> Tuple[Dict[str, List[str]], List[Dict[str, Any]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload["per_paper"]
    predictions = {row["paper_id"]: list(row["predicted"]) for row in rows}
    return predictions, rows


def compare_metrics(committed: Dict[str, Any], recomputed: Dict[str, Any]) -> List[str]:
    problems: List[str] = []
    for key in METRICS:
        left = committed[key]
        right = recomputed[key]
        for field in ("precision", "recall", "f1", "tp", "predicted", "gold"):
            expected = left[field]
            actual = right[field]
            if isinstance(expected, float):
                if abs(expected - actual) > TOLERANCE:
                    problems.append(f"{key}.{field}: committed={expected} recomputed={actual}")
            elif expected != actual:
                problems.append(f"{key}.{field}: committed={expected} recomputed={actual}")
    return problems


def micro_f1(rows: Sequence[Dict[str, Any]], key: str) -> float:
    tp = sum(int(row[TP_KEY[key]]["tp"]) for row in rows)
    predicted = sum(int(row["predicted_concepts"]) for row in rows)
    gold = sum(int(row[GOLD_KEY[key]]) for row in rows)
    precision = tp / predicted if predicted else 0.0
    recall = tp / gold if gold else 0.0
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def bootstrap_ci(
    rows: Sequence[Dict[str, Any]], key: str, samples: int, seed: int = 42
) -> Tuple[float, float]:
    rng = random.Random(seed)
    values: List[float] = []
    for _ in range(samples):
        draw = [rows[rng.randrange(len(rows))] for _ in rows]
        values.append(micro_f1(draw, key))
    values.sort()
    low = values[int(0.025 * len(values))]
    high = values[min(len(values) - 1, int(0.975 * len(values)))]
    return low, high


def paired_difference_ci(
    new_rows: Sequence[Dict[str, Any]],
    old_rows: Sequence[Dict[str, Any]],
    key: str,
    samples: int,
    seed: int = 42,
) -> Tuple[float, float]:
    """Bootstrap CI for F1(new) - F1(old) with the same resampled papers."""
    old_by_id = {row["paper_id"]: row for row in old_rows}
    paired = [(row, old_by_id[row["paper_id"]]) for row in new_rows if row["paper_id"] in old_by_id]
    rng = random.Random(seed)
    values: List[float] = []
    for _ in range(samples):
        indices = [rng.randrange(len(paired)) for _ in paired]
        new_draw = [paired[i][0] for i in indices]
        old_draw = [paired[i][1] for i in indices]
        values.append(micro_f1(new_draw, key) - micro_f1(old_draw, key))
    values.sort()
    low = values[int(0.025 * len(values))]
    high = values[min(len(values) - 1, int(0.975 * len(values)))]
    return low, high


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--compare", type=Path, help="Older result file for a paired F1 difference")
    parser.add_argument("--bootstrap", type=int, default=0, help="Bootstrap resamples for 95%% CI")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    fixture = load_fixture(args.fixture)
    predictions, rows = load_predictions(args.results)
    missing = [paper.paper_id for paper in fixture if paper.paper_id not in predictions]
    if missing:
        print(f"FAIL: no predictions for {len(missing)} fixture papers: {missing[:3]}")
        return 1

    recomputed = score(fixture, predictions)
    committed = json.loads(args.results.read_text(encoding="utf-8"))
    problems = compare_metrics(committed, recomputed)

    print(f"Fixture:  {args.fixture}")
    print(f"Results:  {args.results}")
    print(f"Papers:   {len(fixture)}")
    print("")
    header = f"{'metric':28} {'committed':>10} {'recomputed':>11} {'delta':>8}  status"
    print(header)
    print("-" * len(header))
    for key in METRICS:
        left = committed[key]["f1"]
        right = recomputed[key]["f1"]
        status = "OK" if abs(left - right) <= TOLERANCE else "MISMATCH"
        print(f"{key:28} {left:10.4f} {right:11.4f} {right - left:8.4f}  {status}")

    if args.bootstrap:
        print("")
        print(f"95% bootstrap CI ({args.bootstrap} resamples, seed={args.seed}):")
        for key in METRICS:
            low, high = bootstrap_ci(rows, key, args.bootstrap, args.seed)
            print(f"  {key:28} {micro_f1(rows, key):.3f}  [{low:.3f}, {high:.3f}]")

    if args.compare:
        old_rows = json.loads(args.compare.read_text(encoding="utf-8"))["per_paper"]
        print("")
        print(f"Paired difference vs {args.compare.name} (95% bootstrap CI):")
        for key in METRICS:
            diff = micro_f1(rows, key) - micro_f1(old_rows, key)
            low, high = paired_difference_ci(rows, old_rows, key, args.bootstrap or 5000, args.seed)
            print(f"  {key:28} {diff:+.3f}  [{low:+.3f}, {high:+.3f}]")

    print("")
    if problems:
        print(f"FAIL: {len(problems)} mismatched field(s)")
        for problem in problems[:20]:
            print(f"  {problem}")
        return 1
    print("PASS: every committed metric matches an independent recomputation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
