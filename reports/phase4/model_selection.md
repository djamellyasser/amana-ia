# Calibration decision record

Seed 42 throughout. The objective in configs/phase4/evaluation_config.json was written before reporting replay. Maximize F2 minus 0.35 times negative-document FPR minus 0.10 times positive-document any-miss rate. Among final variants prefer FPR ≤ 10% if feasible, then maximize objective with micro F1 as tiebreak. The calibration population comprised 877 positive and 123 negative documents. This objective accepts some extra masking to reduce misses.

|Final variant|Objective|Negative flagged|Positive missed|
|---|---:|---:|---:|
|E15a|0.7143|28|452|
|E15b|0.7143|28|448|
|E15c|0.8136|28|229|
|Context checks + F1 thresholds|0.9107|6|174|
|Context checks + F2 thresholds|0.9174|9|126|
|Context checks + global threshold|0.9100|6|176|

The selected configuration uses F2 thresholds. Relative to global it trades three additional flagged negatives for 50 fewer missed positive documents. The margin is narrow and fold instability warrants human validation. No challenge labels entered threshold or policy selection. Neither diagnosis after the freeze nor the comparative tables should be used to reselect a model.
