# E14 · assigning roles

Mask each target with <MONEY> and other detected amounts with <OTHER_MONEY>. Compare five, ten and twenty tokens per side with sentence context. Train on 21,983 annotated examples. Exact detector examples were deduplicated against gold. No distinct eligible supplemental corpus candidates or trusted negative amounts remained. TF-IDF combines word unigrams and bigrams with character 3–5 grams, minimum frequency three documents, sublinear TF and balanced linear classifiers. Seed 42. Model selection uses calibration end-to-end financial F1.

|System|Window|Calibration F1|Reporting F1|Challenge F1|
|---|---|---:|---:|---:|
|Rules|Sentence|65.34%|75.93%|26.40%|
|Logistic regression|20|98.52%|89.47%|65.03%|
|Linear SVM|20|97.46%|90.03%|56.03%|

Logistic regression won calibration. The SVM's reporting advantage did not trigger reselection. E14d was deferred given only six wrong roles among 472 detected calibration spans for the winner and no reliable OTHER examples. No ensemble superiority was established.

Oracle accuracy was 89.76% on reporting and 65.31% on challenge. Conditional predicted-span accuracy was 89.70% and 65.16%. See role_metrics.csv for macro and weighted scores, individual roles, languages and unseen masked strings. Exact-string novelty can include incidental context differences. Undefined precision is missing. Confusion counts are in confusion_metrics.csv. Batch timings and uncompressed serialized sizes are in role_runtime_metrics.csv. The selected compressed artifact is described in model_metadata.json.

Only the rule baseline abstains as OTHER. The fitted classifiers have four classes. A separate six-item synthetic price probe in diagnostics.py tests this blind spot without fitting or selecting anything. All financial pipeline outputs require review. An independently annotated OTHER set is a deployment prerequisite.
