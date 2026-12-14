# E12 · operating points

The minimum observed mapped scores were 0.20001079 on calibration, 0.20000885 on reporting and 0.20039618 on challenge. No inference below 0.20 was evaluated. These are decision thresholds. No claim about probability calibration follows.

The search used 16 thresholds from 0.20 through 0.95 inclusive in 0.05 increments. At each trial raw mapped candidates competed directly with E2, E3b and C under policy b. This also changes the location of overlap handling relative to E11. The global winner was 0.90. For each label independently, hold others at global and maximize label F1, F2 or recall. The constrained run requires at least 70% precision and at most one point of additional negative FPR. Where fewer than 25 raw or gold examples exist or no threshold qualifies, retain global. Recombine and rescore each complete vector. F2 equals 5 TP divided by 5 TP + FP + 4 FN.

|Calibration|F1|F2|FP|Negative flagged|Positive with miss|
|---|---:|---:|---:|---:|---:|
|Global|79.09%|72.54%|188|24|708|
|F1|80.98%|76.93%|348|28|613|
|F2|78.48%|78.66%|812|43|580|
|Constrained|81.09%|76.04%|261|26|637|

E12b won the privacy objective. Template-disjoint two-fold validation refit choices inside each training fold. E12b held-out F1 was 79.95% and 74.76% versus global 80.09% and 75.77%. This is limited support for stable label-specific gains. Reporting FP fell from E11's 3,130 to 1,943 but exceeded the global 1,021. Challenge FP increased from 148 to 185. With safeguards and dedicated components E15 selected the F2 vector instead. See entity_thresholds.json and threshold_search.csv for complete vectors and denominators.
