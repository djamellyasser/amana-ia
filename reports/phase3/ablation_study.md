# Component ablation · reporting only

Each row uses 15,627 gold occurrences, 477 empty messages and 3,523 positive messages. Strict precision uses TP plus FP as denominator. F1 uses twice TP divided by twice TP plus FP and FN.

| Arm | System | TP | FP | FN | Micro F1 | Negative alarms | Positive misses |
|---|---|---:|---:|---:|---:|---:|---:|
| A | E1 | 4,367 | 464 | 11,260 | 42.69% | 200 | 3,508 |
| B | E2 | 5,106 | 95 | 10,521 | 49.03% | 15 | 3,500 |
| C | E3b | 2,597 | 51 | 13,030 | 28.42% | 29 | 3,523 |
| E | E4 | 7,703 | 146 | 7,924 | 65.62% | 44 | 3,165 |
| CPU cue resource | C | 3,258 | 0 | 12,369 | 34.50% | 0 | 3,523 |
| Rules plus cues | E2+C | 8,364 | 95 | 7,263 | 69.45% | 15 | 3,003 |
| Rules, lookup and cues | E4+C | 9,687 | 146 | 5,940 | 76.10% | 44 | 2,828 |

E3a tied E3b on reporting. CPU experiment C denotes the cue detector, separate from the requested ablation arm C. Neural-only D, rules plus neural F and complete G are unmeasured. The dictionary adds 1,323 net TP and 51 FP to E2+C, including 29 additional negative documents flagged. Its marginal effect after neural NER remains unresolved.

![Ablation](../../results/phase3/figures/ablation.png)

On 1,058 challenge mentions, E4 had 313 TP and E4+C had 314. Both produced ten FP. The challenge was diagnostic only. [Complete counts](../../results/phase3/comparison/ablation_results.csv)
