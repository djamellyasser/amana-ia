# E6 · zero-shot span detection

The checkpoint and GLiNER package were unavailable. No low-threshold candidates, sensitivity curve, selected threshold or neural recall exist. [Dependency log](../../results/phase3/runtime/gliner.log) · [Model inventory](model_inventory.md).

The adapter proposes English semantic labels, an expanded personal and financial set, and multilingual English, Arabic and French descriptions. Prompt memberships differ, so the expanded comparison changes coverage too. It uses short overlapping windows, checks token budget and treats truncation warnings as failures. On calibration only, retain overlapping candidates at a floor just below 0.20, then filter at 0.20 through 0.70 in steps of 0.10. Compare precision, recall, F1, unseen-name recall and negative FPR. The sensitivity plot is conditional on real results.

The selection score weights unseen PERSON recall by 0.5, full recall by 0.3, precision by 0.2 and subtracts 0.25 times negative-document FPR. Break ties with F1. This is a proposed preference, not a calibrated privacy cost. A low threshold can increase false positives and overlapping spans. Confidence values are only comparable within one configuration. Numeric predictions from GLiNER are excluded from semantic fusion.

The CPU cue control recovered 1,308/2,467 unseen names on reporting. No inference about GLiNER follows from this result.
