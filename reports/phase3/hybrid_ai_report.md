# Fusion · measured controls and unmeasured neural systems

E8 requires E6. E9 requires E7 and E9d requires E7d. E10 requires a calibrated neural winner. None ran. The implementation combines frozen E2, optional E3b and a semantic adapter through one text-only interface. Exact duplicate and overlapping spans compete by source order, then longer span, earlier offset and lexical tie breaks. Regex wins over semantic models, then normalized lookup, then the CPU cue control. Cross-family scores are never ranked against one another. Thresholds are source-specific. Conflict counts contain no text.

## Additional CPU control

C derives a left-context dictionary from training. Split left context on clause boundaries, remove trailing delimiters, and keep up to five words occurring at least 25 times with a dominant label share of at least 0.98. Retain the four lexical labels. Extract the rest of the clause with length and digit constraints. This is a corpus-specific resource, independent of any pretrained model. The fixed cutoffs were chosen as engineering defaults. No challenge labels were used to choose them.

An invented example such as “Nom = Lina Exemple.” illustrates the cue mechanism. A different sentence such as “La personne qui signe ici se présente comme Lina Exemple.” need not match. Fifty-three percent unseen-name recall in the synthetic split is consistent with substantial reuse of such cues.

## Comparison with frozen E4

On 4,000 reporting messages, E4+C increased TP from 7,703 to 9,687 and held FP at 146. The number of positive documents with a miss fell from 3,165 to 2,828 of 3,523. Negative alarms were 44/477 for both. TP, FP and FN for NIN, NIF, CCP, RIB, RIP and CARD_NUMBER were identical to E2. This check concerns the CPU fusion only.

The resolver logged 853 duplicate PERSON spans, 227 LOCATION, 128 ADDRESS and 55 PROFESSION. Eleven profession overlaps favored lookup and reduced unseen profession hits from 87 to 76 of 223. In the independent diagnostic, E4+C added only one TP to E4 and missed a span in 393/400 positive documents.

[Conflict counts](../../results/phase3/comparison/conflicts.csv) · [Label scores](../../results/phase3/comparison/per_entity_metrics.csv)
