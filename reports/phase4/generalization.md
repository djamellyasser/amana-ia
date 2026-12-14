# Generalization diagnostics

Unseen means the exact surface was absent for this label in training. This measures surface novelty only. Repeated templates can still transfer almost verbatim. The provisional challenge lacks independent adjudication.

|Unseen label|Reporting E10a → E15|Challenge E10a → E15|
|---|---:|---:|
|PERSON|2181 → 2372 / 2467|333 → 328 / 386|
|ADDRESS|174 → 322 / 471|2 → 4 / 47|
|LOCATION|525 → 674 / 842|10 → 10 / 10|
|PROFESSION|107 → 143 / 223|0 → 3 / 18|

Reporting unseen PERSON recall improved 7.74 points. Challenge lost 1.30 points. The four semantic strata differ sharply in size. Perfect challenge location recall represents just ten mentions. Unseen address recall remains particularly weak.

|Language|Reporting E15 F1|Challenge E15 F1|
|---|---:|---:|
|Arabic|94.47%|81.73%|
|Darija|91.96%|71.22%|
|French|95.71%|85.71%|
|Arabizi|91.29%|73.48%|
|Mixed|95.80%|85.57%|

The overall gap is 14.33 points. Reporting met the listed engineering targets. Challenge missed overall recall and F1, unseen PERSON, financial, card, phone and negative FPR. One missed phone out of 48 gives 97.92%. Email reached 93/94. See per_language_metrics.csv and generalization_metrics.csv. Document bootstrap does not account for correlations across shared generator families.
