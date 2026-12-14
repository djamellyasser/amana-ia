# Generalization, errors and uncertainty

## Exposure and context

Exact membership uses the literal string under the same training label. Cues are a separate resource. The reporting split has 3,193 seen and 12,434 unseen occurrences. E4+C recovered 2,785 and 6,902 respectively, a gap of 31.71 percentage points. E4 recovered 2,785 and 4,918. The 500-message challenge covers just 16 labels and lacks human review.

| Reporting E4+C class | Seen hits / gold | Unseen hits / gold | Seen minus unseen, points |
|---|---:|---:|---:|
| PERSON | 1,619/1,619 | 1,308/2,467 | 46.98 |
| LOCATION | 535/535 | 394/842 | 53.21 |
| ADDRESS | 309/309 | 206/471 | 56.26 |
| PROFESSION | 134/134 | 76/223 | 65.92 |

Only the three authorized data files were used. Context sidecars were excluded. The explicit proxy flags a colon, equals sign, em dash or doubled space immediately before the span, or a reverse field arrow after it. All other mentions enter the implicit proxy. This imperfect formatting test can misclassify prose and plain fields. It differs from Phase 2. E4+C recovered 3,417/5,761 explicit-proxy and 6,270/9,866 implicit-proxy mentions, a −4.24 point difference. E4 recovered 2,613 and 5,090. Label mix and template reuse confound the pooled gap. [Class-specific denominators](../../results/phase3/comparison/generalization_metrics.csv)

## Language

| Variant | Documents | E4+C TP / gold | FP | Recall | Micro F1 |
|---|---:|---:|---:|---:|---:|
| Modern Standard Arabic | 799 | 1,884/3,104 | 42 | 60.70% | 74.91% |
| Darija | 801 | 1,837/3,092 | 38 | 59.41% | 73.97% |
| Arabizi | 810 | 2,015/3,154 | 13 | 63.89% | 77.77% |
| French | 792 | 1,903/3,084 | 21 | 61.71% | 76.00% |
| Mixed | 798 | 2,048/3,193 | 32 | 64.14% | 77.68% |

E4+C led measured recall and micro F1 in every variant. The challenge result of 1/386 unseen PERSON mentions versus 1,308/2,467 on reporting cautions against language-wide claims. C and E2+C tied E4+C on unseen reporting names.

## Failure analysis

E4+C had 5,838 unpaired misses, 44 unpaired false positives, 45 overlapping wrong types and 57 same-type partial spans. No other same-type boundary errors occurred. Each paired error counts as both FP and FN. Partial card numbers sometimes looked like phone numbers. There were 2,522 strict misses among 3,168 financially ambiguous review candidates. This group is selected by label, so it does not prove ambiguity caused each miss.

Of 3,453 compound-name proxy spans (hyphen or more than two words), 990 were missed. Arabic-script misses were 589/2,025. Latin-script misses were 570/2,061. Latin script is a review queue for possible transliteration errors. No parallel spelling alignment or manual cause labels were available. CPU controls process full strings. Long-document truncation is unassessed for neural systems.

## Uncertainty

Seed 42, 1,000 document resamples with replacement, 95% percentile intervals. E4+C recall 61.99% [61.04, 62.97], F1 76.10% [75.36, 76.85], unseen-name recall 53.02% [50.54, 55.52] and missed-document share 80.27% [78.85, 81.60]. E4 recall 49.29% [48.37, 50.21]. Repeated scenarios can narrow document-level intervals. These intervals describe this corpus only.

[Intervals](../../results/phase3/comparison/intervals.csv) · [Overlap errors](../../results/phase3/comparison/error_analysis.csv) · [Review flags](../../results/phase3/comparison/review.csv)
