# Measurement protocol

## Corpus and split controls

The loader accepts train and dev only. The Arabic README describes 50,000 documents, including 5,000 reserved for test. Only 45,000 were checked. The test file was listed but never opened. The generator source includes the three sets of request phrases. No held-out phrase is a detector rule. Preview is a training derivative and never contributes counts. Original generation used 20261214. New sampling uses 42.

Python code points, zero-based starts and exclusive ends follow the [Arabic annotation guidelines](dataset/GUIDELINES_AR.md). Labels and values are literal, retaining units and internal separators. Validation checks slices and local numbering by first occurrence of each label/value pair. It cannot prove semantic completeness. Normalization happens only on analysis copies. No detector receives transformed text, gold spans, metadata or IDs.

## Descriptive measures

A document with no mentions is negative. Repeat means more mentions than distinct typed values. Two distinct PERSON strings proxy multiple people. Exact unique counts ignore identity across documents. Co-occurrence counts unordered document presence and is symmetric. Diversity divides distinct strings by mentions. Word lengths split on whitespace. Vocabulary uses case-folded runs of letters, marks and decimal digits. Script fractions count Arabic or Latin letters and decimal digits over all characters. Mixed script is a weak proxy for language mixing, sensitive to email and abbreviations.

## Leakage diagnostics

Seen fraction weights each dev mention by occurrence. Jaccard divides set intersection by union. NFKC, case folding and collapsed whitespace define normalized text. Typed templates substitute spans from right to left before normalization. Unannotated references remain, which can hide repetition. Ordered label sequences provide a coarser comparison. SHA-256 keys identify frequency rows without publishing templates. Generator IDs are audited independently.

The same seed selects 500 dev indices for raw-normalized and typed-template searches. Fit L2-normalized character trigram TF-IDF on training only. Multiply sparse batches of 20 queries against the transposed training matrix. Report nearest cosine distributions and counts at or above 0.90. This sample cannot rule out other near duplicates. The context diagnostic takes the last Unicode word before each known start, including digits, and uses the most frequent training label for that word. Ties follow first occurrence. Unknown contexts count as failures. It measures conditional predictability only.

## Evaluation

A detector adapter exposes detect(text) and a supported label set within the schema. Map model labels and token offsets to original Python spans before evaluation. Use evaluate with rows, experiment name and declared coverage. The same interface can wrap Presidio, GLiNER, NER and hybrid systems. Those models were not run.

Per document, intersect multisets of (start, end, label). Excess predictions are FP and remaining gold occurrences are FN. A wrong label costs both. Precision is TP/(TP+FP), recall is TP/(TP+FN), F1 is 2TP/(2TP+FP+FN). A zero denominator becomes JSON null or an empty CSV cell. Micro pools counts. Macro averages defined class F1 values, retaining zeros for unsupported classes with gold. Each subgroup recomputes these measures. Restricted scopes filter both sides by label. A prediction of a supported type over an excluded gold type remains FP. Negative FPR is the share of originally empty documents with any output. Documents with FN count strict misses, including wrong types or boundaries. This is a detection proxy, not measured exposure after masking.

After scoring, pair unmatched overlaps greedily in gold order, preferring identical spans, then greatest intersection, then same label. Wrong type takes precedence. A contained shorter prediction is partial. Other same-label overlaps are boundary errors. Unpaired spans are misses or false positives. Review flags may overlap. Formatting marks missed digit strings containing spaces or separators. Ambiguity flags cross-type overlaps. Language flags mark supported misses where another language achieved full recall for that label. These signals require review before causal attribution.
