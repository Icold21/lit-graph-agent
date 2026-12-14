"""Recompute committed SciERC and LitGraph-E2E metrics without an LLM.

The benchmark itself calls an LLM, so re-running it is slow and stochastic.
This script verifies the *scoring* half independently: it loads the frozen
20-abstract SciERC fixture, replays the predictions stored in a result file and
recomputes every reported metric with :func:`benchmarks.scierc_benchmark.score`.
For LitGraph-E2E it recomputes retrieval and selection from the stored
``ranked_ids`` / ``selected_ids`` and frozen qrels, re-pools extraction counts,
and checks aggregate and bootstrap values. A mismatch means either a result
file or the scorer changed.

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
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks.scierc_benchmark import GoldPaper, score  # noqa: E402

DEFAULT_FIXTURE = PROJECT_ROOT / "benchmarks" / "fixtures" / "scierc20.json"
DEFAULT_RESULTS = PROJECT_ROOT / "benchmarks" / "results" / "scierc_qwen3.5-4b-prompt8.json"
DEFAULT_E2E_RESULTS = PROJECT_ROOT / "benchmarks" / "e2e" / "results" / "e2e_qwen2.5-3b.json"
DEFAULT_E2E_SCENARIOS = PROJECT_ROOT / "benchmarks" / "e2e" / "scenarios.json"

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


def _close(left: float, right: float, tolerance: float = 1e-3) -> bool:
    return abs(left - right) <= tolerance


def verify_e2e(
    results_path: Path,
    scenarios_path: Path,
    bootstrap_samples: int = 0,
) -> List[str]:
    """Recompute LitGraph-E2E metrics from committed per-scenario ids and qrels.

    Retrieval and selection are recomputed from ``ranked_ids`` / ``selected_ids``
    and the frozen qrels. Extraction is re-pooled from the stored per-paper
    counts. No LLM is called.
    """
    from benchmarks.e2e.run_e2e import (  # noqa: PLC0415
        bootstrap_summary,
        prf,
        retrieval_metrics,
        selected_metrics,
    )

    payload = json.loads(results_path.read_text(encoding="utf-8"))
    scenarios_payload = json.loads(scenarios_path.read_text(encoding="utf-8"))
    scenarios = {item["id"]: item for item in scenarios_payload["scenarios"]}
    per_scenario = payload["per_scenario"]
    committed = payload["aggregate"]
    problems: List[str] = []

    if committed["scenarios"] != len(per_scenario):
        problems.append(
            f"scenarios: aggregate={committed['scenarios']} per_scenario={len(per_scenario)}"
        )

    for item in per_scenario:
        scenario = scenarios.get(item["id"])
        if scenario is None:
            problems.append(f"{item['id']}: missing scenario definition")
            continue
        if item["papers"] != len(item["selected_ids"]):
            problems.append(
                f"{item['id']}.papers: declared={item['papers']} "
                f"selected_ids={len(item['selected_ids'])}"
            )
        expected_retrieval = retrieval_metrics(item["ranked_ids"], scenario["qrels"])
        for key, value in expected_retrieval.items():
            if not _close(item["retrieval"][key], value):
                problems.append(
                    f"{item['id']}.retrieval.{key}: committed={item['retrieval'][key]} "
                    f"recomputed={value}"
                )
        expected_selection = selected_metrics(item["selected_ids"], scenario["qrels"])
        for key, value in expected_selection.items():
            if not _close(item["selection"][key], value):
                problems.append(
                    f"{item['id']}.selection.{key}: committed={item['selection'][key]} "
                    f"recomputed={value}"
                )

    def mean(values: Sequence[float]) -> float:
        return round(sum(values) / len(values), 4) if values else 0.0

    retrieval_keys = ["p@5", "strong_p@5", "r@10", "strong_r@10", "ndcg@10", "mrr"]
    selection_keys = ["precision", "recall", "strong_recall"]
    for key in retrieval_keys:
        value = mean([item["retrieval"][key] for item in per_scenario])
        if not _close(committed["retrieval"][key], value):
            problems.append(
                f"aggregate.retrieval.{key}: committed={committed['retrieval'][key]} "
                f"recomputed={value}"
            )
    for key in selection_keys:
        value = mean([item["selection"][key] for item in per_scenario])
        if not _close(committed["selection"][key], value):
            problems.append(
                f"aggregate.selection.{key}: committed={committed['selection'][key]} "
                f"recomputed={value}"
            )

    validation = {
        "accept_rate": mean([item["validation"]["accept_rate"] for item in per_scenario]),
        "valid_total": sum(item["validation"]["valid"] for item in per_scenario),
        "candidates_total": sum(item["validation"]["candidates"] for item in per_scenario),
    }
    for key, value in validation.items():
        if not _close(committed["validation"][key], value):
            problems.append(
                f"aggregate.validation.{key}: committed={committed['validation'][key]} "
                f"recomputed={value}"
            )

    graph = {
        "coverage": mean([item["graph"]["coverage"] for item in per_scenario]),
        "concepts": mean([item["graph"]["concepts"] for item in per_scenario]),
        "edges": mean([item["graph"]["edges"] for item in per_scenario]),
    }
    for key, value in graph.items():
        if not _close(committed["graph"][key], value):
            problems.append(
                f"aggregate.graph.{key}: committed={committed['graph'][key]} recomputed={value}"
            )

    runtimes = [item["runtime_s"] for item in per_scenario]
    runtime_mean = mean(runtimes)
    runtime_median = round(statistics.median(runtimes), 1)
    if not _close(committed["runtime_s"], runtime_mean):
        problems.append(
            f"aggregate.runtime_s: committed={committed['runtime_s']} recomputed={runtime_mean}"
        )
    if not _close(committed["runtime_median_s"], runtime_median, 0.05):
        problems.append(
            "aggregate.runtime_median_s: "
            f"committed={committed['runtime_median_s']} recomputed={runtime_median}"
        )

    success_rate = mean(
        [
            1.0 if item["papers"] > 0 and item["graph"]["qa_errors"] == 0 else 0.0
            for item in per_scenario
        ]
    )
    if not _close(committed["success_rate"], success_rate):
        problems.append(
            f"aggregate.success_rate: committed={committed['success_rate']} "
            f"recomputed={success_rate}"
        )

    papers_total = sum(item["papers"] for item in per_scenario)
    if committed["papers_total"] != papers_total:
        problems.append(
            f"aggregate.papers_total: committed={committed['papers_total']} "
            f"recomputed={papers_total}"
        )

    for name, key in (
        ("extraction_exact", "exact"),
        ("extraction_relaxed", "relaxed"),
        ("extraction_content_relaxed", "content_relaxed"),
    ):
        pooled = {"tp": 0, "predicted": 0, "gold": 0}
        for item in per_scenario:
            if item["extraction"]:
                for field in pooled:
                    pooled[field] += int(item["extraction"][key][field])
        expected = prf(pooled["tp"], pooled["predicted"], pooled["gold"])
        for field in ("precision", "recall", "f1", "tp", "predicted", "gold"):
            if not _close(committed[name][field], expected[field]):
                problems.append(
                    f"aggregate.{name}.{field}: committed={committed[name][field]} "
                    f"recomputed={expected[field]}"
                )

    if bootstrap_samples == 5000:
        recomputed_bootstrap = bootstrap_summary(per_scenario, samples=bootstrap_samples, seed=42)
        for key in ("p@5", "ndcg@10", "content_relaxed_f1", "graph_coverage", "runtime_s"):
            low, high = committed["bootstrap"][key]
            new_low, new_high = recomputed_bootstrap[key]
            if not (_close(low, new_low, 1e-3) and _close(high, new_high, 1e-3)):
                problems.append(
                    f"aggregate.bootstrap.{key}: committed=[{low}, {high}] "
                    f"recomputed=[{new_low}, {new_high}]"
                )

    print(f"E2E results:  {results_path}")
    print(f"E2E scenarios: {scenarios_path}")
    print(f"E2E topics:   {len(per_scenario)}")
    print("E2E retrieval and selection: recomputed from ranked/selected ids + qrels.")
    print("E2E extraction: re-pooled from committed per-paper counts.")
    if bootstrap_samples == 5000:
        print("E2E bootstrap: 5000 resamples, seed=42, compared with committed CIs.")
    return problems


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--compare", type=Path, help="Older result file for a paired F1 difference")
    parser.add_argument("--bootstrap", type=int, default=0, help="Bootstrap resamples for 95%% CI")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--e2e", type=Path, default=DEFAULT_E2E_RESULTS,
                        help="LitGraph-E2E result file to verify (default: committed 19-topic run)")
    parser.add_argument("--e2e-scenarios", type=Path, default=DEFAULT_E2E_SCENARIOS,
                        help="Frozen E2E scenarios with qrels")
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

    e2e_problems: List[str] = []
    if args.e2e.exists():
        print("")
        e2e_problems = verify_e2e(args.e2e, args.e2e_scenarios, args.bootstrap)
    else:
        print("")
        print(f"SKIP E2E: {args.e2e} not found")

    print("")
    if problems or e2e_problems:
        total = len(problems) + len(e2e_problems)
        print(f"FAIL: {total} mismatched field(s)")
        for problem in (problems + e2e_problems)[:20]:
            print(f"  {problem}")
        return 1
    print("PASS: every committed metric matches an independent recomputation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
