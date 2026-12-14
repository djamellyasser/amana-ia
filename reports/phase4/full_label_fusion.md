# E11 · restoring label coverage

E11 preserves E6B thresholding and first-pass resolution. A half-open character intersection includes containment and partial overlap. Adjacent spans survive. Longer spans win within a source tier, then earlier starts, label, source and score. Duplicate, conflict and overlap counters separate same-label repetition from type and boundary disagreements.

E11a keeps regex first. E11b raises the training cue detector above regex and dictionary matches for profession, address and location above GLiNER. E11c additionally rewards currency suffixes and semantic field delimiters and penalizes single-token people. Monetary candidate expansion never changes offsets of existing candidates.

|Policy|Calibration F1|Recall|Negative flagged|
|---|---:|---:|---:|
|a|75.98%|71.37%|50/123|
|b|78.64%|73.80%|50/123|
|c|78.64%|73.80%|50/123|

The first tied policy b advanced. Opening the gate alone raised reporting F1 from 71.11% to 72.31% with 447 additional TP and 304 additional FP. The paired 95% interval on the gain was 1.00–1.40 points. Reprioritization raised the total gain to 4.33 points. Challenge F1 fell from 73.31% to 69.65% and 69.97% respectively. Label access alone did not generalize.
