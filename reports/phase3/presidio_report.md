# E5 · Presidio availability and false-alarm reference

Neither analyzer ran. The isolated installation could not resolve the package index. The [Presidio log](../../results/phase3/runtime/presidio-analyzer.log) and [spaCy log](../../results/phase3/runtime/spacy.log) distinguish this from an unsupported label or zero score. Active recognizers, covered labels, RAM and latency remain unknown.

E5a invokes the unmodified default AnalyzerEngine with English processing. The corpus has no English cohort. Treat a future pass as an out-of-domain control. E5b uses the French spaCy small pipeline with French-language recognizers, applied uniformly without consulting language metadata. This is a French backend sensitivity check. Arabic, Darija and Arabizi lack validated pipelines here. Mixed-language documents are unsupported as a distinct language. A complete multilingual Presidio comparison remains outstanding.

After registry inspection map PERSON, LOCATION, PHONE_NUMBER, EMAIL_ADDRESS and CREDIT_CARD where active. Exclude generic dates, organization, bank account and country-specific identifiers without a defensible mapping. No AmanAI patterns are included. Compare with the observed E2 false-alarm rate of 15/477 reporting negatives and E4 rate of 44/477. These are controls only.

![Reporting false alarms](../../results/phase3/figures/negative.png)
