# AmanAI Phase 5 · archived development evaluation

The tables below document a historical diagnostic run over synthetic development cohorts with cached E15 predictions and a scripted review. They are not an evaluation of the checked-in fictional UI fixture, a human-review study, or an independent/sealed test. The Phase 3B prediction export, Phase 4 classifier, challenge inputs and generated result tables needed to regenerate these values are excluded from the public checkout.

For the current portable review app and its exact commands, see the [Phase 5 local review guide](../../docs/phase5-gui.md). Its cached fictional predictions are illustrative and are not the E15 predictions used for these historical tables.

## Historical review protocol

The archived run replayed E15 guard_recall with cached E6B candidates for fictional challenge index 95. It showed the original in a private terminal. The scripted simulation exercised a missed card automatically and wrote nothing. The protocol used the following sequence.

1. Read the entire original. Type `hints` for rejected E15 proposals. Use `find STRING` for logical offsets, including repeated occurrences. The default document has a missed card. Add it with `add 42 64 CARD_NUMBER`. Inspect the name separately. Recheck all uncovered text.
2. Type `labels` to list allowed labels. Add with `add START END LABEL [GROUP]`, replace a row with `edit ROW START END LABEL [GROUP]` and remove with `remove ROW`. Rows start at one. Offsets start at zero and exclude the end. Python code points differ from UTF-16 indices and displayed RTL order. Splitting an extended grapheme cluster is rejected. Overlaps block preview and approval.
3. Identical spellings default to distinct identities. Explicitly assign the same positive group number within a label to confirm a repeat. Omit the group or use different numbers for different people. An edit replaces the whole row, including its group. Tokens restart per document and skip preexisting tokens.
4. Choose `policy full` (default), `policy complaint` or `policy financial`. The complaint task permits no raw entity fields. Financial extraction permits only SALARY, BALANCE, TRANSACTION_AMOUNT and LOAN_AMOUNT matching the Phase 4 monetary grammar. All direct identifiers and other annotated fields are masked under either task. Check financial labels and boundaries before allowing raw amounts. Unrecognized text remains unchanged. Typed placeholders reveal category and confirmed links.
5. Inspect `preview`, type `APPROVE`, check both views, then confirm with `YES`. Use `export` for a new UTF-8 text file or `quit` to discard. Changed spans and policies require another approval. Existing files are never overwritten. No token dictionary is saved. The terminal and any source input remain sensitive. Avoid recording, shared terminals or retaining scrollback.

The original run supported other calibration fixtures and caller-supplied predictions. That artifact-backed replay is unavailable from this checkout. No matching GLiNER weights were bundled, and live parity was not measured. Its inference used the original classifier plus cached neural candidates with document ID and file digest checks.

## Exposure

All documents are synthetic. Calibration has 1,000 texts and provisional challenge has 500. The mix includes 205 card mentions across multiple separators, 216 addresses, 114 documents with multiple amounts, 145 with repeated name surfaces and 902 containing Arabic letters. These are previously studied development examples. The script uses original half-open gold positions to count how many original code points fall outside the union of replaced intervals. Fully visible means no intersection. Partial means one or more but fewer than all original code points survived. Counts include punctuation and whitespace. A fully covered wrong type may still be misleading. These measures cannot establish anonymity or cover missing gold annotations.

|Cohort|Policy|Span source|Fully visible|Partial|Any visible / required|Visible characters / required|Affected documents / requiring masking|
|---|---|---|---:|---:|---:|---:|---:|
|Calibration|Full or complaint|Gold|0|0|0/3695|0/62529|0/877|
|Calibration|Full or complaint|E15|98|12|110/3695|1357/62529|101/877|
|Calibration|Full or complaint|Simulation|98|12|110/3695|1357/62529|101/877|
|Calibration|Financial|Gold|0|0|0/3221|0/56066|0/877|
|Calibration|Financial|E15|97|12|109/3221|1345/56066|100/877|
|Calibration|Financial|Simulation|97|12|109/3221|1345/56066|100/877|
|Challenge|Full or complaint|Gold|0|0|0/1058|0/14360|0/400|
|Challenge|Full or complaint|E15|117|11|128/1058|1932/14360|113/400|
|Challenge|Full or complaint|Simulation|72|11|83/1058|942/14360|77/400|
|Challenge|Financial|Gold|0|0|0/813|0/12047|0/344|
|Challenge|Financial|E15|117|11|128/813|1932/12047|113/344|
|Challenge|Financial|Simulation|72|11|83/813|942/12047|77/344|

The simulation adds nonoverlapping sequences of four four-digit groups separated by repeated spaces. It was constructed after inspecting fictional card formats. It added 45 challenge cards and zero calibration cards. It leaves 27/160 calibration cards completely visible. Challenge addresses still account for 9 partial and 11 fully visible mentions out of 47. No actual human review was available. Gold is an ideal boundary check. The scripted result cannot estimate human performance.

## Utility on identical tasks

Complaint classification uses a fixed multilingual keyword probe against the complaint document type. Financial extraction runs the same Phase 4 amount detector and fitted role model on both versions. True positives match a multiset of exact original monetary surface and role within each document. Offsets naturally move after replacement. The scorer retains no values on disk.

|Cohort|Text|Complaint correct / documents|Complaint TP / gold|Financial TP / gold|Financial predictions|
|---|---|---:|---:|---:|---:|
|Calibration|Original|949/1000|104/155|466/474|472|
|Calibration|Gold full or complaint|949/1000|104/155|0/474|0|
|Calibration|E15 or simulation full or complaint|948/1000|103/155|0/474|0|
|Calibration|Gold financial|949/1000|104/155|459/474|472|
|Calibration|E15 or simulation financial|948/1000|103/155|460/474|472|
|Challenge|Original|461/500|11/50|159/245|244|
|Challenge|Gold full or complaint|461/500|11/50|0/245|0|
|Challenge|E15 or simulation full or complaint|461/500|11/50|0/245|0|
|Challenge|Gold financial|461/500|11/50|165/245|244|
|Challenge|E15 or simulation financial|461/500|11/50|164/245|244|

The complaint probe has low challenge recall even on originals. Unchanged accuracy establishes little about a production classifier. Financial roles can change when nearby names and addresses become placeholders. The five additional correct challenge fields do not establish a general improvement. Full masking removes recoverable raw monetary utility even when role tokens remain. Keep the financial policy restricted to tasks explicitly requiring amounts.

See results/phase5/metrics.csv, by_label.csv and coverage.csv for aggregate counts. No mapping or example text is stored in these outputs.
