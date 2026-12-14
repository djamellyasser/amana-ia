# Ablation · strict micro F1

|System|Reporting|Challenge|
|---|---:|---:|
|E4+C|76.10%|45.44%|
|E6B|45.57%|50.71%|
|E8|67.55%|70.77%|
|E10a|71.11%|73.31%|
|E11|75.44%|69.97%|
|E12|79.30%|68.33%|
|E15a · financial|86.01%|76.39%|
|E15b · structured|84.64%|68.40%|
|E15c · both|90.96%|76.45%|
|E15 · selected|93.84%|79.51%|

E15a–c add modules to E12b. E15 also changes thresholds and contextual checks. The following controlled removals retain the E15 configuration and remove only a source's proposals. Contextual checks can still use corroboration from the precomputed modules.

|Removed or replaced|Reporting F1|Challenge F1|
|---|---:|---:|
|GLiNER financial only|93.89%|79.90%|
|Normalized dictionary|92.99%|76.68%|
|Training cues including reverse|89.37%|79.61%|
|Dedicated financial predictions|86.89%|70.50%|
|Structured predictions|89.24%|79.51%|
|All GLiNER|93.51%|58.14%|
|Global 0.90 instead of per-label|94.93%|79.75%|

GLiNER adds 761 correct reporting spans at the cost of 756 FP. Its financial hits add 17 FP and zero TP on reporting and 10 FP and zero TP on challenge after dedicated extraction. Test review-only routing for those hits in a new calibration cycle. The global threshold yields higher reporting F1 but loses 287 TP and leaves 156 more positive documents with misses. E13 and E14 task results are in financial_detection.md and financial_classification.md. E14F full-schema F1 penalizes unsupported classes. Use its supported row for standalone assessment.
