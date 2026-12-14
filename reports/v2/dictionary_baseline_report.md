# E3 · training vocabulary as a detector

V1 supplies 1,128 dictionary keys for either variant. V2 supplies 37,136 exact and 36,749 folded keys. No key mapped to two supported labels. Ordinary-word ambiguity remains possible because an untagged use does not create a second label.

| Split | Variant | Four-label precision | Recall | Micro F1 | All-label micro F1 |
|---|---|---:|---:|---:|---:|
| V1 | E3a / E3b | 100% | 100% | 100% | 50.12% |
| V2 | E3a / E3b | 98.06% | 39.82% | 56.64% | 28.63% |
| Challenge | E3a | 87.80% | 13.51% | 23.41% | 12.63% |
| Challenge | E3b | 89.13% | 15.38% | 26.24% | 14.26% |

![Dictionary performance](../../results/v2/figures/06.png)

Both variants recovered all 7,913 V1 lexical mentions. On V2 they recovered 3,239, missed 4,895 and produced 64 false positives. Normalization added ten challenge locations, from 42/52 to 52/52, with no improvement on names or addresses. This is spelling recovery. No evidence of new-name recognition emerged.

[Per-label counts](../../results/v2/dictionary/per_entity_metrics.csv) · [Runtime](../../results/v2/dictionary/latency_metrics.csv) · [Exposure and denominators](../../results/v2/dictionary/strata.csv)
