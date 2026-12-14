# AmanAI Phase 4 · development diagnostics

**Retain E15 guard_recall for a supervised prototype.** Require full-document human review. The challenge misses prohibit autonomous release. No sealed set was evaluated. The development and provisional challenge cohorts have been examined previously.

|Cohort and model|TP|FP|FN|Precision|Recall|Micro F1|Macro F1|F2|Negative flagged|Positive with miss|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Reporting E10a|10442|3298|5185|76.00%|66.82%|71.11%|57.55%|68.47%|190/477|2884/3523|
|Reporting E15|14710|1014|917|93.55%|94.13%|93.84%|92.70%|94.02%|30/477|636/3523|
|Challenge E10a|644|55|414|92.13%|60.87%|73.31%|40.21%|65.30%|10/100|313/400|
|Challenge E15|807|165|251|83.02%|76.28%|79.51%|62.65%|77.54%|11/100|212/400|

The paired gain in micro F1 was 22.73 points on reporting and 6.20 on challenge. Percentile 95% intervals from 1,000 paired document resamples with seed 42 were 22.07–23.31 and 4.08–8.35 points. E15 tripled total challenge false positives, although the number of flagged negative documents grew by one.

The strict scorer intersects multisets of start, end and label. The full 18-label scope excludes undefined classes from the macro mean, leaving 18 reporting and 16 challenge classes. Common means the 13 mapped E6B classes for full systems. E14F is a specialist outside that common comparison. Structured includes phone and email. Denominators follow directly from TP + FN and TP + FP. Missing metrics stay blank.

E15 reporting misses comprised 460 uncovered, 158 intersecting with a different boundary and 299 exact spans assigned the wrong label. Challenge counts were 117, 23 and 111. Even a fully overlapping prediction may have the wrong type. These are detection measurements. Privacy after pseudonymization was never tested.

The [fusion audit](fusion_audit.md) isolates useful excluded labels. [Thresholds](threshold_optimization.md) show that label-wise calibration can increase false positives relative to a stricter global threshold. [Financial extraction](financial_classification.md) supports lightweight supervision. Reporting recall rose from 102/2294 to 2047/2294 and challenge from 0/245 to 159/245. Loan and salary recall lagged at 76.06% and 79.28% on reporting. Transfers and loans fell to 48.98% and 58.33% on challenge. Balance precision there was only 40.96%.

See [generalization](generalization.md), [ablations](ablation_study.md), [model selection](model_selection.md) and [fine-tuning](fine_tuning_decision.md). Next validate new groups with independent annotators, especially cards, addresses, monetary distractors and code-switching. Measure live adapter parity and end-to-end latency before deciding whether to fine-tune GLiNER. Defer XLM-R training. No FastAPI, React or pseudonymization implementation was introduced.
