# LitGraph-E2E — controlled end-to-end benchmark

This is the step from the KP2 concept-extraction benchmark to a **full-pipeline
benchmark**. Instead of scoring only extracted concepts on a fixed abstract, it
runs the real workflow end to end:

```text
topic -> search -> validate -> rank/select -> synthesize -> graph -> bibliography -> QA
```

Only one component is replaced: the live retrieval APIs. The benchmark serves a
frozen SciERC corpus through a local BM25 index, so the run is reproducible
without network access and without depending on Semantic Scholar or arXiv
availability. Everything downstream is production code.

---

## 1. Why this benchmark exists

The KP2 benchmark answered one question:

> Given an abstract, how many gold concepts does the extractor recover?

It did **not** answer the questions a user actually cares about:

- does the system find relevant papers for a topic?
- does the LLM validator keep them?
- does selection preserve the relevant ones?
- does the generated graph cover the topic?
- does QA pass?
- how long does a run take?

LitGraph-E2E measures those stages in one pass and exposes where quality is
lost.

---

## 2. Data and relevance labels

- **Corpus:** 500 SciERC abstracts with gold entity annotations.
- **Topics:** 19 scenarios, each described by three SciERC concepts.
- **Seed exclusion:** the abstract the concepts were taken from is removed from
  the corpus, so the query cannot be answered by returning the seed itself.
- **Qrels:** derived from gold annotations, not from the system:
  - **grade 2** — the abstract shares two or three topic concepts;
  - **grade 1** — the abstract shares exactly one topic concept;
  - **grade 0** — no shared concept.

Example scenario:

```text
topic: "Scientific literature on accuracy, parsing, and parsers, ..."
concepts: accuracy, parsing, parsers
qrels: 47 abstracts share at least one concept; 6 share at least two
```

The protocol is intentionally transparent: it measures whether the pipeline
works with **concept-level topical relevance**, not whether it reproduces a
human editorial judgment. The labels are reproducible from `scenarios.json`.

---

## 3. What is measured

| Stage | Metric | Meaning |
| --- | --- | --- |
| Retrieval | P@5 | Fraction of top-5 BM25 results sharing at least one topic concept |
| Retrieval | Strong P@5 | Fraction of top-5 sharing at least two concepts |
| Retrieval | R@10 | Fraction of all relevant abstracts found in top-10 |
| Retrieval | Strong R@10 | Fraction of abstracts with 2+ concepts found in top-10 |
| Retrieval | nDCG@10 | Graded ranking quality (grade 2 > grade 1) |
| Retrieval | MRR | How early the first relevant abstract appears |
| Validation | Accept rate | Share of retrieved candidates accepted by the LLM validator |
| Selection | Precision / recall | Overlap of the 5 selected papers with the relevant set |
| Selection | Strong recall | Share of 2+ concept papers that survive validation and selection |
| Extraction | Exact / relaxed / content F1 | Concept quality on the selected abstracts |
| Graph | Concept coverage | Share of topic concepts represented by concept hubs |
| QA | Success rate | Runs with at least one paper and zero QA errors |
| Runtime | Seconds per topic | Wall-clock cost of the full run |

Micro extraction metrics pool all selected papers. Retrieval and selection are
averaged over scenarios.

---

## 4. Results

Run: `qwen2.5:3b`, 19 topics × 5 papers, 95 papers total, 0 QA errors.

| Stage | Metric | Value |
| --- | --- | ---: |
| Retrieval | P@5 | 0.484 |
| Retrieval | Strong P@5 | 0.221 |
| Retrieval | R@10 | 0.224 |
| Retrieval | Strong R@10 | 0.516 |
| Retrieval | nDCG@10 | 0.459 |
| Retrieval | MRR | 0.882 |
| Validation | Accept rate | 0.500 |
| Selection | Precision | 0.484 |
| Selection | Recall | 0.122 |
| Selection | Strong recall | 0.361 |
| Extraction | Exact F1 | 0.325 |
| Extraction | Relaxed F1 | 0.473 |
| Extraction | Content relaxed F1 | 0.508 |
| Graph | Concept coverage | 0.544 |
| QA | Success rate | 1.000 |
| Runtime | Mean / median seconds per topic | 126.2 / 81.0 |

95% bootstrap CI over the 19 topics (5,000 resamples):

| Metric | Point | 95% CI |
| --- | ---: | --- |
| P@5 | 0.484 | [0.400, 0.568] |
| nDCG@10 | 0.459 | [0.383, 0.537] |
| Content relaxed F1 | 0.508 | [0.478, 0.540] |
| Graph coverage | 0.544 | [0.404, 0.684] |

Candidate funnel:

```text
retrieved 190 -> validated 95 -> selected 95 -> relevant selected 46
```

![LitGraph-E2E summary](results/e2e_qwen2.5-3b.png)

### What the numbers say

1. **The first relevant paper is usually ranked first.** MRR 0.882 with P@5
   0.484 means the retriever gets the topic early but the tail of the top-5 is
   noisy.
2. **Strong precision is much lower than broad precision.** 0.484 → 0.221:
   many papers mention one topic concept but not two, so multi-concept coverage
   is the weak spot.
3. **The validator is a real filter.** It accepts 95 of 190 candidates (50%).
   Without it, the selected set would contain more off-topic papers.
4. **Selection does not add another filter.** It keeps all validated papers
   (5 per topic), so its precision equals retrieval P@5. The bottleneck is
   upstream retrieval, not the cutoff.
5. **Extraction is slightly lower than on the KP2 sample.** Content relaxed F1
   0.508 against 0.550 on the earlier 8-topic run; the 19-topic set includes
   more diverse and keyword-like topics, so this is the more realistic estimate.
6. **Graph coverage is 0.544.** About 1.6 of 3 topic concepts become hubs on
   average; coverage is limited by which papers were selected, not by graph
   writing.
7. **QA is stable.** All 19 runs finish with zero errors and zero warnings.

### Honest limitations

- The retrieval backend is **BM25 over a frozen corpus**, not the live
  Semantic Scholar / arXiv / web stack. Retrieval numbers measure this replay
  backend, not API recall.
- Scientometric ranking is **disabled**: SciERC has no citation metadata, so
  all candidates have score 0 and BM25 order is preserved. The benchmark does
  not evaluate citation-aware ranking or elbow cutoff.
- Topics are built from SciERC concepts, so they are more keyword-like than a
  free-form user request.
- The sample is 19 topics and one model (`qwen2.5:3b`), one run per topic.
- Relation extraction is still not scored; the graph stage measures coverage
  and QA integrity, not typed scientific relations.

---

## 5. Reproduce

```bash
# 1. Download SciERC
curl -L -o sciERC_raw.tar.gz https://nlp.cs.washington.edu/sciIE/data/sciERC_raw.tar.gz
tar -xzf sciERC_raw.tar.gz

# 2. Rebuild the frozen scenarios (optional; scenarios.json is committed)
python benchmarks/e2e/build_scenarios.py \
  --data-dir ./raw_data \
  --output benchmarks/e2e/scenarios.json

# 3. Run the full pipeline on 19 topics
python benchmarks/e2e/run_e2e.py \
  --data-dir ./raw_data \
  --model qwen2.5:3b \
  --papers 5 \
  --output benchmarks/e2e/results/e2e_qwen2.5-3b.json

# 4. Recompute metrics from an existing result (no LLM calls, no raw data)
python benchmarks/e2e/run_e2e.py \
  --output benchmarks/e2e/results/e2e_qwen2.5-3b.json \
  --rescore

# 5. Plot
python benchmarks/e2e/plot_e2e.py benchmarks/e2e/results/e2e_qwen2.5-3b.json
```

A run takes about 81 seconds per topic (median) on a local 3B model; the full
19-topic benchmark takes roughly 25–40 minutes depending on model latency.
Generated vaults go to `benchmarks/e2e/runs/` and are not committed.

Use `--resume` to continue an interrupted run. Completed topics are loaded from
`runs/<scenario>/result.json`, in-progress topics reuse LLM responses from the
disk cache (`.litgraph_cache/llm/`), and a cached topic produced with a
different `--papers` value is rerun instead of mixed into the new result.

---

## 6. Files

| File | Purpose |
| --- | --- |
| `build_scenarios.py` | Builds topics and qrels from SciERC annotations |
| `scenarios.json` | Frozen topics and relevance labels |
| `run_e2e.py` | Full-pipeline runner, metrics and Markdown report |
| `plot_e2e.py` | Summary chart |
| `results/e2e_qwen2.5-3b.json` | Raw per-scenario results and predictions |
| `results/e2e_qwen2.5-3b.md` | Human-readable summary |
| `results/e2e_qwen2.5-3b.png` | Stage metrics and candidate funnel |

---

## 7. How this complements the SciERC benchmark

| Question | KP2 SciERC | KP3 LitGraph-E2E |
| --- | --- | --- |
| Concept extraction quality | yes | yes |
| Retrieval and ranking | no | yes |
| LLM validation | no | yes |
| Paper selection | no | yes |
| Graph construction | no | yes |
| QA / runtime | no | yes |
| Reproducible without network | yes | yes |
| Live API behavior | no | no |

The two benchmarks are not substitutes. SciERC gives a clean, comparable
concept-level signal; LitGraph-E2E shows what happens when the whole system is
wired together and where the next engineering effort should go.
