# LitGraph-E2E — controlled end-to-end benchmark

- Model: `qwen2.5:3b`
- Scenarios: 8
- Papers per topic: 5
- Runtime: 76.4375 s per scenario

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

| Scenario | P@5 | Strong P@5 | R@10 | nDCG@10 | Selected | Rel. recall | Strong recall | Concept coverage | QA errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| e2e_01 | 0.20 | 0.20 | 0.02 | 0.17 | 5 | 0.02 | 0.17 | 1.00 | 0 |
| e2e_02 | 0.80 | 0.60 | 0.50 | 0.81 | 5 | 0.33 | 0.75 | 1.00 | 0 |
| e2e_03 | 0.40 | 0.00 | 0.07 | 0.23 | 5 | 0.03 | 0.00 | 0.33 | 0 |
| e2e_04 | 0.60 | 0.20 | 0.23 | 0.54 | 5 | 0.14 | 0.33 | 1.00 | 0 |
| e2e_05 | 0.20 | 0.20 | 0.25 | 0.45 | 5 | 0.08 | 0.25 | 0.67 | 0 |
| e2e_06 | 0.60 | 0.20 | 0.19 | 0.45 | 5 | 0.12 | 0.20 | 0.33 | 0 |
| e2e_07 | 0.40 | 0.20 | 0.19 | 0.51 | 5 | 0.08 | 0.20 | 0.67 | 0 |
| e2e_08 | 0.60 | 0.60 | 0.11 | 0.46 | 5 | 0.06 | 0.50 | 0.33 | 0 |
