# Research decision · benchmark multilingual span models next

The dictionary baseline accounts for all 7,913 V1 lexical mentions. The same strategy, fitted only on V2 training, misses every one of the 4,895 V2 family-held-out lexical mentions. E4 improves full-schema V2 F1 over E2, but 3,935 positive messages still contain a strict miss.

**An exploratory frozen transformer benchmark is justified.** Compare a local multilingual span model alone and fused with frozen E2, using the same strict evaluator. Make held-out PERSON recall, class-specific context gaps, negative-document FPR, missed-document rate, memory and P95 latency primary diagnostics. Separate direct template overlap and group uncertainty estimates by scenario. Do not select a system on V1 micro F1 alone.

Before a final claim, obtain blind challenge annotations, add absent identifier classes, diversify natural writing and reduce residual correlations in negatives. No transformer or pseudonymization was run. Both final sets remain reserved.

[Release](dataset_v2_report.md) · [Comparison](v1_vs_v2_comparison.md) · [Challenge](challenge_set_report.md) · [Dictionary](dictionary_baseline_report.md) · [Hybrid](hybrid_dictionary_report.md) · [Exposure analysis](generalization_report.md) · [Arabic report](summary_ar.md) · [Reproduction](../../docs/v2/generation_methodology.md)
