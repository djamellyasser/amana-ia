# E13 · monetary boundaries

Explicit currency and digit or scale expressions form internal MONEY candidates. Decimal preserves amounts in the written denomination, with no centime conversion, exchange rate or inference from an isolated number. The parser treats a three-digit suffix as grouping and one or two as fractional digits. It supports Arabic-Indic numerals, space variants, common French and Arabic scales and selected Arabizi forms. It is a partial grammar. Currency-free values, mixed compound number words, ambiguous references and unusual punctuation require review.

|Cohort|Exact hits / gold|FP|Precision|Recall and overlap recall|F1|
|---|---:|---:|---:|---:|---:|
|Calibration|472/474|0|100%|99.58%|99.79%|
|Reporting|2282/2294|0|100%|99.48%|99.74%|
|Challenge|244/245|0|100%|99.59%|99.80%|

Every overlapping prediction included the matched currency. Currency inclusion is conditional on finding the amount. There were no independent numeric normalization references in the permitted records. Unit fixtures test Decimal behavior separately. See money_metrics.csv for each language. These results say little about distinguishing prices from personal financial amounts.
