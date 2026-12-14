# AmanAI · research decision

**Keep E2 as the structured-value baseline. Defer fine-tuning for generalization claims.** On the same six classes E2 reached 100% micro F1 versus E1's 79.66%. Across the full schema E2 recall was 65.13%. PERSON alone accounted for 5,493 of 8,251 misses.

The [profile](eda_report.md) shows balanced topics and languages. The [audit](data_quality_report.md) shows complete training coverage of names and locations and a highly predictive preceding token. No exact duplicate documents were found. These facts can coexist because the generator varies values and order while reusing dictionaries and cues.

**Next experiment.** Freeze E2. Compare it with a training-only exact-value lookup baseline for the four unsupported labels, with longest nonoverlapping matches and explicit ambiguity reporting. Evaluate on dev and a separately authored synthetic challenge stratified by familiar versus unseen values and explicit versus implicit cues. Report strict recall by stratum, negative document FPR, missed-document share and latency. This measures how much a dictionary alone can explain before adding multilingual NER. Keep the original test sealed.

[Detector report](regex_baseline_report.md) · [Methods](../docs/methodology.md) · [Arabic summary](summary_ar.md)
