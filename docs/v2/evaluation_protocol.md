# Evaluation protocol

## Data firewall

Only V1 training supplies V1 dictionaries. Only V2 training supplies V2 and challenge dictionaries. The loader in src.v2.common rejects test access and delegates V1 loading to the original loader. Detector calls receive only a Python string. Captured predictions are paired with annotations and sidecar contexts outside inference. No training labels enter the contextual regex model.

## Systems

E1 and E2 use frozen Phase 1 code and configuration. E3a builds a first-word and token-count index over PERSON, LOCATION, PROFESSION and ADDRESS. Unicode word boundaries constrain complete exact spans. E3b case-folds, applies NFKD, removes combining marks and tatweel, folds selected punctuation and Arabic letter variants and compresses whitespace. Grapheme offsets recover original slices. Cross-label collisions abstain. E4 combines E2 with E3b. Greedy resolution selects globally longer spans first, then earlier start and label order. Duplicate spans collapse and the winning source is retained. Optional priorities favor regex or dictionary. A longest span can suppress two shorter ones.

## Metrics and denominators

Use Phase 1 multiset exact matches of start, exclusive end and type, independently per document. Wrong labels cost both FP and FN. Precision divides correct by predicted, recall by gold, F1 equals twice TP divided by twice TP plus FP and FN. Micro pools counts. Macro excludes only classes without predictions or references. Unsupported classes with gold keep zero F1 in the all-label scope. The supported scope is specific to each system. Undefined fractions are blank or null. Per-language and per-topic files retain both scopes.

Negative FPR divides empty documents with any prediction by all originally empty documents. Missed-document rate divides documents with a strict FN by documents containing gold for the active scope. Measurement includes a lightweight prediction capture append, excludes dictionary fitting, evaluation and disk I/O. Timing is a single sequential CPU pass.

Seen means exact same training string under the same label, even for E3b. Explicit means a labeled field or directly named identifier in V2. Implicit includes unstructured role-bearing prose. These tags describe generation style and are imperfect semantic proxies. V1 uses known prose-prefix suffixes from `scripts/dataset/generate.py`, so ambiguous wording can be misclassified. Challenge tags are independently assigned in the authored markup. Cue novelty is separate from explicitness.

The strata table gives hits, mention counts, recall and signed recall gaps for every detector by scope and class. V2 also crosses exact exposure with cue-family exposure and isolates reserved lexical roots. Label mix confounds aggregate gaps. Inspect PERSON separately. A negative gap means the second group has higher recall. None of these metrics measures downstream privacy.

## Audit

Recompute Phase 1 slice and local-ID checks, plus paired age and date consistency at each release date. Compare normalized text and typed templates. Character trigram TF-IDF uses training IDF, batches of twenty and 500 seeded dev queries per split. Near means maximum cosine at least 0.90. The majority preceding-word diagnostic assumes the true start. Negative-status probes use 50-tree random forests, depth eight, minimum leaf ten and seed 42. Features are character length, total Arabic and ASCII question marks, punctuation counts, and their combination with digit count. AUC measures ranking on dev, with 0.5 indicating chance.
