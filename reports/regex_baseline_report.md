# Regex baseline · 5,000 development messages

**E2 missed at least one gold span in 4,293 of 4,800 positive documents (89.44%).** Its supported-class F1 is high, but it cannot protect the corpus alone. No masking or utility experiment was run.

| Mode and scope | TP | FP | FN | Precision % | Recall % | Micro F1 % | Macro F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| E1 all 18 | 5,743 | 2,355 | 17,922 | 70.92 | 24.27 | 36.16 | 27.38 |
| E2 all 18 | 15,414 | 0 | 8,251 | 100.00 | 65.13 | 78.89 | 76.91 |
| E1 supported and common 6 | 5,743 | 2,355 | 578 | 70.92 | 90.86 | 79.66 | 82.14 |
| E2 common 6 | 6,321 | 0 | 0 | 100.00 | 100.00 | 100.00 | 100.00 |
| E2 supported 14 | 15,414 | 0 | 338 | 100.00 | 97.85 | 98.92 | 98.89 |

E1 covers PHONE, EMAIL, DATE_OF_BIRTH, AGE, CARD_NUMBER and CCP. E1 also leaves NIN, NIF, RIB, RIP, SALARY, LOAN_AMOUNT, BALANCE and TRANSACTION_AMOUNT unsupported. E2 adds these eight using field cues. Neither covers PERSON, LOCATION, ADDRESS or PROFESSION. Per-type precision with no predictions is undefined. Those classes retain zero F1 when gold is present.

Both modes triggered on zero of 200 negative messages. The generator makes these easy to distinguish. E1 missed a span in 4,755 positive messages. E2's all-label micro F1 ranges from 77.89% on mixed text to 80.27% on Darija. Shared cues and fixed formats limit extrapolation.

| CPU pass | Mean ms | Median ms | P95 ms | Documents/s |
|---|---:|---:|---:|---:|
| E1 | 0.0524 | 0.0455 | 0.1048 | 19,079 |
| E2 | 0.1026 | 0.0904 | 0.2037 | 9,747 |

## Error review

Automatic overlap pairing assigned E1 15,567 unpaired misses and 2,355 incorrect types. Of these, 909 RIB, 861 NIN and 553 RIP spans overlapped card guesses. Another 25 NIN and 7 CCP overlapped phone guesses. All 2,355 count as both FP and FN. There were zero standalone false positives, partial matches or same-type boundary errors under this precedence. Cross-type errors can also have wrong boundaries.

All E2 errors were misses. Unsupported PERSON (5,493), PROFESSION (819), LOCATION (810) and ADDRESS (791) account for 7,913. SALARY accounts for 338, split across mixed (118), standard Arabic (111) and French (109). The remaining two variants had full salary recall. The generator contains verbal salary expressions outside the configured cues. This is a plausible cause, and the review flags alone cannot prove it.

| Invented fragment, independent of corpus text | Diagnostic interpretation |
|---|---|
| `RIB 0000 0000 0000 0000 0000` | E1 accepts the first 16 digits as a card. E2 uses the account cue. |
| `مدة القرض 35 سنة` | E1 accepts a duration as an age. E2 requires an age cue. |
| `Je gagne chaque mois 42 500 DA` | The salary role is implicit for the current rules. |

Test longer-number exclusion, verbal salary cues and cue-free hard negatives on a fresh development challenge. Prioritize multilingual span detection for the four unsupported labels. [Scores](../results/regex/overall_metrics.json), [per-language recall](../results/regex/language_recall.csv), [error pairs](../results/regex/error_analysis.csv), [review flags](../results/regex/review_flags.csv) and [timing](../results/regex/latency_metrics.json) retain only aggregates.
