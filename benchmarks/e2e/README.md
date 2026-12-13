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
- **Topics:** 8 scenarios, each described by three SciERC concepts.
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

Run: `qwen2.5:3b`, 8 topics × 5 papers, 40 papers total, 0 QA errors.

| Stage | Metric | Value |
| --- | --- | ---: |
| Retrieval | P@5 | 0.475 |
| Retrieval | Strong P@5 | 0.275 |
| Retrieval | R@10 | 0.194 |
| Retrieval | Strong R@10 | 0.412 |
| Retrieval | nDCG@10 | 0.452 |
| Retrieval | MRR | 0.875 |
| Validation | Accept rate | 0.500 |
| Selection | Precision | 0.475 |
| Selection | Recall | 0.108 |
| Selection | Strong recall | 0.300 |
| Extraction | Exact F1 | 0.396 |
| Extraction | Relaxed F1 | 0.517 |
| Extraction | Content relaxed F1 | 0.550 |
| Graph | Concept coverage | 0.667 |
| QA | Success rate | 1.000 |
| Runtime | Seconds per topic | 76.4 |

Candidate funnel:

```text
retrieved 80 -> validated 40 -> selected 40 -> relevant selected 19
```

![LitGraph-E2E summary](results/e2e_qwen2.5-3b.png)

### What the numbers say

1. **The first relevant paper is usually ranked first.** MRR 0.875 with P@5
   0.475 means the retriever gets the topic early but the tail of the top-5 is
   noisy.
2. **Strong precision is lower than broad precision.** 0.475 → 0.275: many
   papers mention one topic concept but not two, so multi-concept coverage is
   the weak spot.
3. **The validator is a real filter.** It accepts 40 of 80 candidates (50%).
   Without it, the selected set would contain more off-topic papers.
4. **Selection does not add another filter.** It keeps all validated papers
   (5 per topic), so its precision equals retrieval P@5. The bottleneck is
   upstream retrieval, not the cutoff.
5. **Extraction on selected papers is consistent with KP2.** Content relaxed F1
   0.550 is close to the 0.512 of the 3B SciERC run; the pipeline does not lose
   concept quality when it runs end to end.
6. **Graph coverage is 0.667.** Two of three topic concepts become hubs on
   average; coverage is limited by which papers were selected, not by graph
   writing.
7. **QA is stable.** All 8 runs finish with zero errors and zero warnings.

### Honest limitations

- The retrieval backend is **BM25 over a frozen corpus**, not the live
  Semantic Scholar / arXiv / web stack. Retrieval numbers measure this replay
  backend, not API recall.
- Scientometric ranking is **disabled**: SciERC has no citation metadata, so
  all candidates have score 0 and BM25 order is preserved. The benchmark does
  not evaluate citation-aware ranking or elbow cutoff.
- Topics are built from SciERC concepts, so they are more keyword-like than a
  free-form user request.
- The sample is 8 topics and one model (`qwen2.5:3b`), one run per topic.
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

# 3. Run the full pipeline on 8 topics
python benchmarks/e2e/run_e2e.py \
  --data-dir ./raw_data \
  --model qwen2.5:3b \
  --papers 5 \
  --output benchmarks/e2e/results/e2e_qwen2.5-3b.json

# 4. Recompute metrics from an existing result (no LLM calls)
python benchmarks/e2e/run_e2e.py \
  --data-dir ./raw_data \
  --output benchmarks/e2e/results/e2e_qwen2.5-3b.json \
  --rescore

# 5. Plot
python benchmarks/e2e/plot_e2e.py benchmarks/e2e/results/e2e_qwen2.5-3b.json
```

A run takes about 76 seconds per topic on a local 3B model; the full benchmark
takes about 10 minutes. Generated vaults go to `benchmarks/e2e/runs/` and are
not committed.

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
