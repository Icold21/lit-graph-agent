from pathlib import Path

from benchmarks.e2e.run_e2e import (
    concept_coverage,
    dcg,
    retrieval_metrics,
    selected_metrics,
)

SCENARIOS = Path(__file__).resolve().parents[1] / "benchmarks" / "e2e" / "scenarios.json"


def test_dcg_orders_grades():
    assert dcg([2, 1, 0]) > dcg([1, 2, 0])
    assert round(dcg([2]), 4) == 3.0


def test_retrieval_metrics_counts_broad_and_strong():
    qrels = {"a": 2, "b": 1, "c": 0}
    metrics = retrieval_metrics(["a", "c", "b"], qrels)
    assert metrics["p@5"] == round(2 / 5, 4)
    assert metrics["strong_p@5"] == round(1 / 5, 4)
    assert metrics["r@10"] == 1.0
    assert metrics["strong_r@10"] == 1.0
    assert metrics["mrr"] == 1.0


def test_selection_metrics_split_strong_and_broad():
    qrels = {"a": 2, "b": 1, "c": 2, "d": 0}
    metrics = selected_metrics(["a", "d"], qrels)
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == round(1 / 3, 4)
    assert metrics["strong_recall"] == 0.5


def test_concept_coverage_uses_relaxed_matching():
    assert concept_coverage(["parsing", "accuracy"], ["Syntactic parsing", "Accuracy"]) == 1.0


def test_committed_scenarios_are_well_formed():
    import json

    payload = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    scenarios = payload["scenarios"]
    assert len(scenarios) == 19
    for scenario in scenarios:
        assert len(scenario["concepts"]) == 3
        assert scenario["seed_paper"] not in scenario["qrels"]
        assert scenario["qrels"]
        assert set(scenario["qrels"].values()) <= {1, 2}


def test_committed_aggregate_recomputes_without_llm(tmp_path):
    import json

    from benchmarks.verify_metrics import (
        DEFAULT_E2E_RESULTS,
        DEFAULT_E2E_SCENARIOS,
        verify_e2e,
    )

    problems = verify_e2e(DEFAULT_E2E_RESULTS, DEFAULT_E2E_SCENARIOS)
    assert problems == []

    payload = json.loads(DEFAULT_E2E_RESULTS.read_text(encoding="utf-8"))
    payload["aggregate"]["extraction_content_relaxed"]["f1"] = 0.999
    mutated = tmp_path / "mutated.json"
    mutated.write_text(json.dumps(payload), encoding="utf-8")
    assert verify_e2e(mutated, DEFAULT_E2E_SCENARIOS)
