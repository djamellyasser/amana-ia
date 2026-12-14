# V1 versus V2 · matched development diagnostics

Training establishes vocabulary and artifact models. The test partitions are excluded. Changes in percentages are percentage points.

| Metric | V1 | V2 | Change | Interpretation |
|---|---:|---:|---:|---|
| Training PERSON strings | 308 | 30,391 | +30,083 | Wider naming space |
| Training LOCATION strings | 24 | 98 | +74 | Includes parallel scripts |
| Training PROFESSION strings | 12 | 130 | +118 | Work domains include variants |
| Training ADDRESS strings | 784 | 6,517 | +5,733 | More street and number pairs |
| Unique typed values / train mentions | 55.47% | 78.83% | +23.36 | Less surface repetition |
| Unseen dev mentions | 51.43% | 79.51% | +28.08 | Includes random numbers |
| Unseen dev names | 0% | 59.85% | +59.85 | Held-out evaluation now possible |
| Unique typed templates / train docs | 99.975% | 99.905% | −0.070 | Slight regression |
| Shared typed templates | 0 | 7 | +7 | Familiar designs can recur |
| Preceding-word accuracy | 90.17% | 52.50% | −37.67 | Gold starts still given |
| Negative share | 4% | 12% | +8 | More hard negatives |
| Question-count AUC | 1.000 | 0.496 | −0.504 | Near chance |
| Length AUC | 0.976 | 0.700 | −0.275 | Residual signal |
| Punctuation AUC | 1.000 | 0.751 | −0.249 | Residual signal |
| Combined artifact AUC | 1.000 | 0.859 | −0.141 | Still exploitable |
| Exact or normalized duplicates | 0 | 0 | 0 | No direct repeats across open files |
| Normalized near matches ≥0.90 | 0/500 | 0/500 | 0 | Sample only |
| Typed near matches ≥0.90 | 0/500 | 127/500 | +25.4 | Structural reuse increased |
| Mean training shapes across NIN, NIF, RIP, RIB, card | 3 | 17 | +14 | More digit grouping patterns |
| Training email shapes | 1 | 108 | +107 | Six prefixes and three domains |
| Salaries with decimal separators on dev | 0% | 38.61% | +38.61 | Broader monetary representation |
| Loan amounts outside loan topics on dev | 132 | 0 | −132 | Scenario restriction enforced |
| Share per language | 20% | 20% | 0 | Preserved |
| Structural or paired-age violations | 0 | 0 | 0 | Release-specific reference dates |

![Diagnostics](../../results/v2/figures/05.png)

The pilot combined-feature AUC was 0.973. Matching neutral fields to financial layouts improved that measure, but length AUC rose from 0.506 to 0.700. Negative length and punctuation matching is incomplete. No two-question shortcut was observed in the release. More diverse lexical values can coexist with greater template similarity. This matters for transformer comparisons.

[Raw comparison](../../results/v2/quality/comparison.csv) · [Pilot](../../results/v2/pilot/V2_artifacts.csv) · [Nearest queries](../../results/v2/quality/V2_nearest.csv) · [Methods](../../docs/v2/evaluation_protocol.md)
