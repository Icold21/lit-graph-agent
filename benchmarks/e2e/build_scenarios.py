"""Build the frozen scenarios for the controlled end-to-end benchmark.

Each scenario is a topic described by three SciERC concepts. Relevance is
derived from the SciERC entity annotations, not from a model:

* grade 2 — the abstract shares two or three concepts;
* grade 1 — the abstract shares exactly one concept;
* grade 0 — the abstract shares none.

The seed abstract is excluded from the corpus so the query is not trivially
answered by the document it was derived from.

Run::

    python benchmarks/e2e/build_scenarios.py \
        --data-dir C:/path/to/sciERC/raw_data \
        --output benchmarks/e2e/scenarios.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks.scierc_benchmark import parse_ann, normalize, unique_texts  # noqa: E402

SEEDS = [
    ("P06-2067", ["accuracy", "parsing", "parsers"]),
    ("W02-1404", ["parallel corpus", "precision", "recall"]),
    ("ICCV_2003_161_abs", ["images", "features", "accuracy"]),
    ("H05-1005", ["machine translation", "English", "machine translation systems"]),
    ("P06-2001", ["machine learning techniques", "precision", "recall"]),
    ("J05-1003", ["parser", "parsing", "F-measure"]),
    ("C92-3165", ["parsing", "parser", "unknown words"]),
    ("P06-1088", ["accuracy", "parser", "parsing"]),
]


def load_docs(data_dir: Path) -> Dict[str, Dict[str, object]]:
    docs: Dict[str, Dict[str, object]] = {}
    for ann in sorted(data_dir.glob("*.ann")):
        text_path = ann.with_suffix(".txt")
        if not text_path.exists():
            continue
        entities = parse_ann(ann)
        content = unique_texts([text for kind, text in entities if kind.lower() != "generic"])
        docs[ann.stem] = {
            "abstract": text_path.read_text(encoding="utf-8").strip(),
            "entities": entities,
            "content": content,
            "content_norm": {normalize(item) for item in content},
        }
    return docs


def topic_sentence(concepts: List[str]) -> str:
    return (
        f"Scientific literature on {concepts[0]}, {concepts[1]}, and {concepts[2]}, "
        "including methods, evaluation, and applications."
    )


def build(data_dir: Path) -> Dict[str, object]:
    docs = load_docs(data_dir)
    scenarios = []
    for index, (seed_id, concepts) in enumerate(SEEDS, start=1):
        if seed_id not in docs:
            raise SystemExit(f"Seed paper not found: {seed_id}")
        keys = [normalize(item) for item in concepts]
        qrels: Dict[str, int] = {}
        for paper_id, doc in docs.items():
            if paper_id == seed_id:
                continue
            shared = sum(1 for key in keys if key in doc["content_norm"])
            if shared >= 2:
                qrels[paper_id] = 2
            elif shared == 1:
                qrels[paper_id] = 1
        if len(qrels) < 3:
            raise SystemExit(f"Scenario {seed_id} has too few relevant papers: {len(qrels)}")
        scenarios.append(
            {
                "id": f"e2e_{index:02d}",
                "seed_paper": seed_id,
                "concepts": concepts,
                "topic": topic_sentence(concepts),
                "requirements": (
                    "Peer-reviewed scientific work with methods, evaluation, "
                    "or applications related to the topic."
                ),
                "qrels": dict(sorted(qrels.items())),
            }
        )
    return {
        "source": "SciERC (Luan et al., EMNLP 2018)",
        "protocol": "grade 2 = two or three concepts shared; grade 1 = exactly one; grade 0 = none",
        "seed_papers_excluded": True,
        "scenarios": scenarios,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("scenarios.json"))
    args = parser.parse_args()
    payload = build(args.data_dir)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for scenario in payload["scenarios"]:
        print(
            f"{scenario['id']}  {scenario['seed_paper']:20}  "
            f"relevant={len(scenario['qrels'])}  key={sum(1 for grade in scenario['qrels'].values() if grade == 2)}"
        )
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
