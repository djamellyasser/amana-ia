# E4 · frozen E2 plus normalized dictionary

Strict full-schema micro F1, shown as percentages. Supported-only metrics, P/R, macro averages and counts are available in the [complete table](../../results/v2/generalization/overall_metrics.csv).

| Detector | V1 dev | V2 dev | Challenge |
|---|---:|---:|---:|
| E1 | 36.16 | 42.98 | 22.19 |
| E2 | 78.89 | 49.49 | 35.84 |
| E3a | 50.12 | 28.63 | 12.63 |
| E3b | 50.12 | 28.63 | 14.26 |
| E4 | 99.28 | 66.11 | 45.33 |

![Hybrid performance](../../results/v2/figures/07.png)

| E4 measure | V1 | V2 | Challenge |
|---|---:|---:|---:|
| TP / FP / FN | 23,327 / 0 / 338 | 9,634 / 189 / 9,688 | 313 / 10 / 745 |
| Precision | 100% | 98.08% | 96.90% |
| Recall | 98.57% | 49.86% | 29.58% |
| Macro F1 | 99.14% | 54.66% | 35.44% |
| Negative documents flagged | 0/200 | 57/600 | 10/100 |
| Positive documents with a miss | 338/4,800 | 3,935/4,400 | 393/400 |
| Mean / P95 ms | 0.308 / 0.561 | 0.290 / 0.534 | 0.130 / 0.259 |
| Documents per second | 3,243 | 3,443 | 7,697 |

E4 adds 3,239 correct V2 spans over E2 but increases negative-document false positives from 21 to 57. Production protection cannot be inferred from this extraction experiment. The frozen V1 configuration and outputs were independently hash-checked. [Language](../../results/v2/generalization/per_language_metrics.csv) · [Topic](../../results/v2/generalization/per_document_metrics.csv) · [Timing](../../results/v2/generalization/latency_metrics.csv)
