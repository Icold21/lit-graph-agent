"""Controlled end-to-end benchmark for the whole LitGraphAgent pipeline.

The benchmark swaps only the retrieval backend: instead of calling live
Semantic Scholar / arXiv / web APIs, it runs the real agent workflow against a
local SciERC corpus with a BM25 index. Everything downstream is production code:

    search -> validate -> rank/select -> synthesize -> graph -> bibliography -> QA

This measures retrieval, LLM validation, selection, concept extraction, graph
construction and QA in one pass, with relevance labels derived from SciERC
annotations rather than from the system itself.

Usage::

    python benchmarks/e2e/run_e2e.py \
        --data-dir C:/path/to/sciERC/raw_data \
        --scenarios benchmarks/e2e/scenarios.json \
        --model qwen2.5:3b \
        --output benchmarks/e2e/results/e2e_qwen2.5-3b.json
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import logging
import math
import re
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks.scierc_benchmark import (  # noqa: E402
    GoldPaper,
    parse_ann,
    relaxed_match,
    score,
    unique_texts,
)
from lit_graph.agent.core import LiteratureAgent  # noqa: E402
from lit_graph.config import settings  # noqa: E402
from lit_graph.llm.providers import UniversalLLMProvider  # noqa: E402

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


class BM25Index:
    """Small, dependency-free BM25 index over SciERC abstracts."""

    def __init__(self, documents: Dict[str, str], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_ids = list(documents)
        self.tokens = {doc_id: tokenize(text) for doc_id, text in documents.items()}
        self.lengths = {doc_id: len(tokens) for doc_id, tokens in self.tokens.items()}
        self.avg_length = sum(self.lengths.values()) / max(1, len(self.lengths))
        doc_freq: Counter = Counter()
        for tokens in self.tokens.values():
            doc_freq.update(set(tokens))
        total = max(1, len(self.doc_ids))
        self.idf = {
            term: math.log(1 + (total - count + 0.5) / (count + 0.5))
            for term, count in doc_freq.items()
        }
        self.term_freq = {
            doc_id: Counter(tokens) for doc_id, tokens in self.tokens.items()
        }

    def scores(self, query: str) -> Dict[str, float]:
        query_terms = tokenize(query)
        results: Dict[str, float] = {}
        for doc_id in self.doc_ids:
            length = self.lengths[doc_id]
            frequency = self.term_freq[doc_id]
            value = 0.0
            for term in query_terms:
                if term not in frequency:
                    continue
                tf = frequency[term]
                denominator = tf + self.k1 * (1 - self.b + self.b * length / self.avg_length)
                value += self.idf.get(term, 0.0) * tf * (self.k1 + 1) / denominator
            results[doc_id] = value
        return results


class LocalCorpusEngine:
    """Search engine that returns BM25 results from a frozen SciERC corpus."""

    def __init__(self, documents: Dict[str, Dict[str, Any]], exclude: Iterable[str] = ()):
        self.documents = {key: value for key, value in documents.items() if key not in set(exclude)}
        self.index = BM25Index({key: value["abstract"] for key, value in self.documents.items()})
        self.calls: List[Dict[str, Any]] = []

    def available_engines(self) -> List[str]:
        return ["semantic_scholar"]

    def search_and_rank(
        self,
        query: str,
        top_k: int = 25,
        engines: Sequence[str] | None = None,
        fallback_engines: Sequence[str] | None = None,
        min_results: int = 5,
    ) -> List[Dict[str, Any]]:
        scores = self.index.scores(query)
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        self.calls.append({"query": query, "top_k": top_k, "ranked": ranked[:top_k]})
        results = []
        for doc_id, value in ranked[:top_k]:
            doc = self.documents[doc_id]
            results.append(
                {
                    "id": doc_id,
                    "title": doc_id,
                    "authors": [],
                    "year": 2018,
                    "venue": "SciERC",
                    "doi_or_url": None,
                    "pdf_url": None,
                    "abstract": doc["abstract"],
                    "citation_count": 0,
                    "influential_citation_count": 0,
                    "source_engine": "local_corpus",
                    "retrieval_score": round(value, 6),
                }
            )
        return results

    def expand_citations(self, paper_id: str, limit: int = 3) -> Dict[str, List[str]]:
        return {"references": [], "citations": []}


# --------------------------------------------------------------------- metrics
def dcg(grades: Sequence[int]) -> float:
    return sum((2 ** grade - 1) / math.log2(index + 2) for index, grade in enumerate(grades))


def retrieval_metrics(ranked_ids: Sequence[str], qrels: Dict[str, int], k: int = 10) -> Dict[str, float]:
    top = list(ranked_ids[:k])
    grades = [qrels.get(doc_id, 0) for doc_id in top]
    relevant_total = sum(1 for grade in qrels.values() if grade > 0)
    strong_total = sum(1 for grade in qrels.values() if grade >= 2)
    hits = sum(1 for grade in grades if grade > 0)
    strong_hits = sum(1 for grade in grades if grade >= 2)
    ideal = dcg(sorted((g for g in qrels.values() if g > 0), reverse=True)[:k])
    first = next((index + 1 for index, grade in enumerate(grades) if grade > 0), 0)
    return {
        "p@5": round(sum(1 for grade in grades[:5] if grade > 0) / 5, 4) if grades else 0.0,
        "strong_p@5": round(sum(1 for grade in grades[:5] if grade >= 2) / 5, 4) if grades else 0.0,
        "r@10": round(hits / relevant_total, 4) if relevant_total else 0.0,
        "strong_r@10": round(strong_hits / strong_total, 4) if strong_total else 0.0,
        "ndcg@10": round(dcg(grades) / ideal, 4) if ideal else 0.0,
        "mrr": round(1 / first, 4) if first else 0.0,
    }


def prf(tp: int, predicted: int, gold: int) -> Dict[str, float]:
    precision = tp / predicted if predicted else 0.0
    recall = tp / gold if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "predicted": predicted,
        "gold": gold,
    }


def concept_coverage(concepts: Sequence[str], hubs: Sequence[str]) -> float:
    if not concepts:
        return 0.0
    matched = 0
    for concept in concepts:
        if any(relaxed_match(concept, hub) for hub in hubs):
            matched += 1
    return matched / len(concepts)


def load_corpus(data_dir: Path) -> Dict[str, Dict[str, Any]]:
    docs: Dict[str, Dict[str, Any]] = {}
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
        }
    return docs


def selected_metrics(selected: Sequence[str], qrels: Dict[str, int]) -> Dict[str, float]:
    relevant = {doc_id for doc_id, grade in qrels.items() if grade > 0}
    strong = {doc_id for doc_id, grade in qrels.items() if grade == 2}
    hits = set(selected) & relevant
    strong_hits = set(selected) & strong
    return {
        "selected": len(selected),
        "precision": round(len(hits) / len(selected), 4) if selected else 0.0,
        "recall": round(len(hits) / len(relevant), 4) if relevant else 0.0,
        "strong_recall": round(len(strong_hits) / len(strong), 4) if strong else 0.0,
        "hits": len(hits),
        "relevant_total": len(relevant),
    }


def validation_from_activity(run_dir: Path) -> Dict[str, float]:
    """Read candidate/valid counts from the generated hand-off log."""
    path = run_dir / "_Agent_Activity.md"
    searched = valid = selected = 0
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "| `search` |" in line:
                match = re.search(r"candidates=(\d+)", line)
                if match:
                    searched = max(searched, int(match.group(1)))
            elif "| `validate` |" in line:
                match = re.search(r"valid_candidates=(\d+)", line)
                if match:
                    valid = max(valid, int(match.group(1)))
            elif "| `rank_select` |" in line:
                match = re.search(r"selected=(\d+)", line)
                if match:
                    selected = max(selected, int(match.group(1)))
    return {
        "candidates": searched,
        "valid": valid,
        "selected": selected,
        "accept_rate": round(valid / searched, 4) if searched else 0.0,
    }


def run_scenario(
    scenario: Dict[str, Any],
    corpus: Dict[str, Dict[str, Any]],
    llm: UniversalLLMProvider,
    run_dir: Path,
    papers: int,
) -> Dict[str, Any]:
    engine = LocalCorpusEngine(corpus, exclude={scenario["seed_paper"]})
    agent = LiteratureAgent(llm=llm, search_engine=engine)
    started = time.perf_counter()
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured), contextlib.redirect_stderr(captured):
        state, _vault = agent.initialize_base(
            base_id=scenario["id"],
            topic=scenario["topic"],
            requirements=scenario["requirements"],
            citation_format="APA 7th",
            vault_path=str(run_dir),
            max_papers=papers,
        )
    runtime = time.perf_counter() - started

    selected = list(state.papers)
    ranked = [doc_id for doc_id, _ in engine.calls[0]["ranked"]] if engine.calls else []
    retrieval = retrieval_metrics(ranked, scenario["qrels"])

    gold_papers = []
    predictions: Dict[str, List[str]] = {}
    for doc_id in selected:
        doc = corpus[doc_id]
        gold_papers.append(
            GoldPaper(paper_id=doc_id, abstract=doc["abstract"], entities=doc["entities"])
        )
        predictions[doc_id] = list(state.papers[doc_id].extracted_concepts)
    extraction = score(gold_papers, predictions) if gold_papers else None

    qa = agent.last_qa_report or {}
    issues = qa.get("issues", []) if isinstance(qa, dict) else []
    qa_errors = sum(1 for issue in issues if issue.get("severity") == "error")
    qa_warnings = sum(1 for issue in issues if issue.get("severity") == "warning")

    result: Dict[str, Any] = {
        "id": scenario["id"],
        "seed_paper": scenario["seed_paper"],
        "topic": scenario["topic"],
        "concepts": scenario["concepts"],
        "runtime_s": round(runtime, 1),
        "retrieval": retrieval,
        "selection": selected_metrics(selected, scenario["qrels"]),
        "validation": validation_from_activity(run_dir),
        "selected_ids": selected,
        "ranked_ids": ranked[:10],
        "extraction": {
            "exact": extraction["concepts_all_exact"],
            "relaxed": extraction["concepts_all_relaxed"],
            "content_relaxed": extraction["concepts_content_relaxed"],
        }
        if extraction
        else None,
        "graph": {
            "concepts": len(state.concepts),
            "edges": len(state.edges),
            "coverage": round(concept_coverage(scenario["concepts"], list(state.concepts)), 4),
            "qa_errors": qa_errors,
            "qa_warnings": qa_warnings,
        },
        "papers": len(selected),
    }
    return result


def bootstrap_summary(results: Sequence[Dict[str, Any]], samples: int = 5000, seed: int = 42) -> Dict[str, Any]:
    """Percentile bootstrap over topics for the headline E2E metrics."""
    import random

    rng = random.Random(seed)
    keys = ["p@5", "ndcg@10"]
    values: Dict[str, List[float]] = {key: [] for key in keys}
    content_f1: List[float] = []
    coverage: List[float] = []
    runtimes: List[float] = []

    for _ in range(samples):
        draw = [results[rng.randrange(len(results))] for _ in results]
        for key in keys:
            values[key].append(sum(item["retrieval"][key] for item in draw) / len(draw))
        tp = sum(item["extraction"]["content_relaxed"]["tp"] for item in draw if item["extraction"])
        predicted = sum(item["extraction"]["content_relaxed"]["predicted"] for item in draw if item["extraction"])
        gold = sum(item["extraction"]["content_relaxed"]["gold"] for item in draw if item["extraction"])
        content_f1.append(prf(tp, predicted, gold)["f1"])
        coverage.append(sum(item["graph"]["coverage"] for item in draw) / len(draw))
        runtimes.append(sum(item["runtime_s"] for item in draw) / len(draw))

    def interval(series: List[float]) -> List[float]:
        ordered = sorted(series)
        return [
            round(ordered[int(0.025 * len(ordered))], 4),
            round(ordered[min(len(ordered) - 1, int(0.975 * len(ordered)))], 4),
        ]

    return {
        "p@5": interval(values["p@5"]),
        "ndcg@10": interval(values["ndcg@10"]),
        "content_relaxed_f1": interval(content_f1),
        "graph_coverage": interval(coverage),
        "runtime_s": interval(runtimes),
    }


def aggregate(results: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    def mean(values: Sequence[float]) -> float:
        return round(sum(values) / len(values), 4) if values else 0.0

    retrieval_keys = ["p@5", "strong_p@5", "r@10", "strong_r@10", "ndcg@10", "mrr"]
    selection_keys = ["precision", "recall", "strong_recall"]
    summary = {
        "scenarios": len(results),
        "retrieval": {
            key: mean([item["retrieval"][key] for item in results]) for key in retrieval_keys
        },
        "selection": {
            key: mean([item["selection"][key] for item in results]) for key in selection_keys
        },
        "validation": {
            "accept_rate": mean([item["validation"]["accept_rate"] for item in results]),
            "valid_total": sum(item["validation"]["valid"] for item in results),
            "candidates_total": sum(item["validation"]["candidates"] for item in results),
        },
        "graph": {
            "coverage": mean([item["graph"]["coverage"] for item in results]),
            "concepts": mean([item["graph"]["concepts"] for item in results]),
            "edges": mean([item["graph"]["edges"] for item in results]),
        },
        "runtime_s": mean([item["runtime_s"] for item in results]),
        "runtime_median_s": round(statistics.median([item["runtime_s"] for item in results]), 1),
        "bootstrap": bootstrap_summary(results),
        "success_rate": mean(
            [1.0 if item["papers"] > 0 and item["graph"]["qa_errors"] == 0 else 0.0 for item in results]
        ),
        "papers_total": sum(item["papers"] for item in results),
    }

    pooled = {"tp": 0, "predicted": 0, "gold": 0}
    for item in results:
        if item["extraction"]:
            for key in pooled:
                pooled[key] += int(item["extraction"]["relaxed"][key])
    summary["extraction_relaxed"] = prf(pooled["tp"], pooled["predicted"], pooled["gold"])

    pooled_exact = {"tp": 0, "predicted": 0, "gold": 0}
    for item in results:
        if item["extraction"]:
            for key in pooled_exact:
                pooled_exact[key] += int(item["extraction"]["exact"][key])
    summary["extraction_exact"] = prf(
        pooled_exact["tp"], pooled_exact["predicted"], pooled_exact["gold"]
    )

    pooled_content = {"tp": 0, "predicted": 0, "gold": 0}
    for item in results:
        if item["extraction"]:
            for key in pooled_content:
                pooled_content[key] += int(item["extraction"]["content_relaxed"][key])
    summary["extraction_content_relaxed"] = prf(
        pooled_content["tp"], pooled_content["predicted"], pooled_content["gold"]
    )
    return summary


def write_markdown(results: Dict[str, Any], path: Path) -> None:
    summary = results["aggregate"]
    lines = [
        "# LitGraph-E2E — controlled end-to-end benchmark",
        "",
        f"- Model: `{results['benchmark']['model']}`",
        f"- Scenarios: {summary['scenarios']}",
        f"- Papers per topic: {results['benchmark']['papers_per_topic']}",
        f"- Runtime: {summary['runtime_s']} s mean / {summary['runtime_median_s']} s median per scenario",
        f"- 95% bootstrap CI: P@5 {summary['bootstrap']['p@5']}, "
        f"nDCG@10 {summary['bootstrap']['ndcg@10']}, "
        f"content F1 {summary['bootstrap']['content_relaxed_f1']}, "
        f"coverage {summary['bootstrap']['graph_coverage']}",
        "",
        "| Stage | Metric | Value |",
        "| --- | --- | ---: |",
        f"| Retrieval | P@5 | {summary['retrieval']['p@5']:.3f} |",
        f"| Retrieval | Strong P@5 | {summary['retrieval']['strong_p@5']:.3f} |",
        f"| Retrieval | R@10 | {summary['retrieval']['r@10']:.3f} |",
        f"| Retrieval | Strong R@10 | {summary['retrieval']['strong_r@10']:.3f} |",
        f"| Retrieval | nDCG@10 | {summary['retrieval']['ndcg@10']:.3f} |",
        f"| Retrieval | MRR | {summary['retrieval']['mrr']:.3f} |",
        f"| Validation | Accept rate | {summary['validation']['accept_rate']:.3f} |",
        f"| Selection | Precision | {summary['selection']['precision']:.3f} |",
        f"| Selection | Recall | {summary['selection']['recall']:.3f} |",
        f"| Selection | Strong recall | {summary['selection']['strong_recall']:.3f} |",
        f"| Extraction | Exact F1 | {summary['extraction_exact']['f1']:.3f} |",
        f"| Extraction | Relaxed F1 | {summary['extraction_relaxed']['f1']:.3f} |",
        f"| Extraction | Content relaxed F1 | {summary['extraction_content_relaxed']['f1']:.3f} |",
        f"| Graph | Concept coverage | {summary['graph']['coverage']:.3f} |",
        f"| QA | Success rate | {summary['success_rate']:.3f} |",
        "",
        "| Scenario | P@5 | Strong P@5 | R@10 | nDCG@10 | Selected | Rel. recall | Strong recall | Concept coverage | QA errors |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in results["per_scenario"]:
        lines.append(
            f"| {item['id']} | {item['retrieval']['p@5']:.2f} | {item['retrieval']['strong_p@5']:.2f} | "
            f"{item['retrieval']['r@10']:.2f} | {item['retrieval']['ndcg@10']:.2f} | "
            f"{item['selection']['selected']} | {item['selection']['recall']:.2f} | "
            f"{item['selection']['strong_recall']:.2f} | {item['graph']['coverage']:.2f} | "
            f"{item['graph']['qa_errors']} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--scenarios", type=Path, default=Path(__file__).with_name("scenarios.json"))
    parser.add_argument("--model", default=settings.llm_model)
    parser.add_argument("--base-url", default=settings.llm_base_url)
    parser.add_argument("--papers", type=int, default=5)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--runs-dir", type=Path, default=Path(__file__).with_name("runs"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results") / "e2e.json")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--rescore", action="store_true", help="Recompute metrics from an existing result file")
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    logging.getLogger("lit_graph").setLevel(logging.ERROR if not args.verbose else logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    settings.enable_elbow_cutoff = False
    settings.search_router_enabled = False
    settings.max_search_candidates = 12 if args.papers <= 5 else args.papers * 3
    settings.candidate_eval_limit = 10 if args.papers <= 5 else args.papers * 2
    settings.llm_cache_enabled = True
    settings.min_concept_papers = 1
    settings.max_concepts_per_paper = 8
    settings.llm_timeout = 600.0
    settings.llm_max_retries = 2

    payload = json.loads(args.scenarios.read_text(encoding="utf-8"))
    scenarios = payload["scenarios"][: args.limit] if args.limit else payload["scenarios"]
    by_id = {scenario["id"]: scenario for scenario in scenarios}

    if args.rescore:
        existing = json.loads(args.output.read_text(encoding="utf-8"))
        refreshed = []
        for item in existing["per_scenario"]:
            scenario = by_id[item["id"]]
            item["retrieval"] = retrieval_metrics(item["ranked_ids"], scenario["qrels"])
            item["selection"] = selected_metrics(item["selected_ids"], scenario["qrels"])
            if (args.runs_dir / item["id"] / "_Agent_Activity.md").exists():
                item["validation"] = validation_from_activity(args.runs_dir / item["id"])
            refreshed.append(item)
        existing["aggregate"] = aggregate(refreshed)
        existing["per_scenario"] = refreshed
        args.output.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_markdown(existing, args.output.with_suffix(".md"))
        print(f"Rescored {args.output}")
        return 0

    if args.data_dir is None:
        print("--data-dir is required unless --rescore is used", file=sys.stderr)
        return 2
    corpus = load_corpus(args.data_dir)
    llm = UniversalLLMProvider(
        api_key=settings.llm_api_key,
        model_name=args.model,
        base_url=args.base_url,
        timeout=settings.llm_timeout,
        max_retries=settings.llm_max_retries,
    )

    args.runs_dir.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    for scenario in scenarios:
        run_dir = args.runs_dir / scenario["id"]
        result_path = run_dir / "result.json"
        result = None
        if args.resume and result_path.exists():
            cached = json.loads(result_path.read_text(encoding="utf-8"))
            if cached.get("papers") == args.papers:
                result = cached
                print(f"{scenario['id']}: cached")
            else:
                print(
                    f"{scenario['id']}: cached with {cached.get('papers')} papers, "
                    f"expected {args.papers}; rerunning"
                )
        if result is None:
            print(f"{scenario['id']}: running ...", flush=True)
            result = run_scenario(scenario, corpus, llm, run_dir, args.papers)
            result_path.parent.mkdir(parents=True, exist_ok=True)
            result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(
                f"{scenario['id']}: papers={result['papers']} "
                f"P@5={result['retrieval']['p@5']:.2f} "
                f"nDCG={result['retrieval']['ndcg@10']:.2f} "
                f"F1={result['extraction']['content_relaxed']['f1'] if result['extraction'] else 0:.2f} "
                f"QA={result['graph']['qa_errors']} "
                f"{result['runtime_s']:.0f}s",
                flush=True,
            )
        results.append(result)

    summary = {
        "benchmark": {
            "name": "LitGraph-E2E",
            "dataset": payload["source"],
            "model": args.model,
            "papers_per_topic": args.papers,
            "scenarios": len(results),
            "seed_papers_excluded": True,
            "retrieval_backend": "local BM25 over SciERC abstracts",
            "ranking": "scientometric ranking disabled (no citation metadata); BM25 order preserved",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        "aggregate": aggregate(results),
        "per_scenario": results,
    }
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_path = args.output.with_suffix(".md")
    write_markdown(summary, markdown_path)
    print(f"Wrote {args.output}")
    print(f"Wrote {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
