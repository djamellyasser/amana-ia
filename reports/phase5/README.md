# AmanAI Phase 5 · local review

Use the original project root with the Phase 4 import, trusted local role classifier, training resources and Python environment. No browser, external service or network inference is used.

```bash
cd /mnt/c/Users/PC/Downloads/DZ-PII-Bank-50K
source /tmp/p4/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m src.phase5.demo --simulate
python -m src.phase5.demo --out protected.txt
```

If the temporary environment is absent, create it first with Python 3.14 and install the Phase 4 lock file.

```bash
python3.14 -m venv /tmp/p4
/tmp/p4/bin/python -m pip install -r configs/phase4/requirements.txt
```

## Review a document

The interactive default replays E15 guard_recall with cached E6B candidates for fictional challenge index 95. It shows the original in a private terminal. The simulation exercises a missed card automatically and writes nothing. A separate interactive practice run can use the following sequence.

1. Read the entire original. Type `hints` for rejected E15 proposals. Use `find STRING` for logical offsets, including repeated occurrences. The default document has a missed card. Add it with `add 42 64 CARD_NUMBER`. Inspect the name separately. Recheck all uncovered text.
2. Type `labels` to list allowed labels. Add with `add START END LABEL [GROUP]`, replace a row with `edit ROW START END LABEL [GROUP]` and remove with `remove ROW`. Rows start at one. Offsets start at zero and exclude the end. Python code points differ from UTF-16 indices and displayed RTL order. Splitting an extended grapheme cluster is rejected. Overlaps block preview and approval.
3. Identical spellings default to distinct identities. Explicitly assign the same positive group number within a label to confirm a repeat. Omit the group or use different numbers for different people. An edit replaces the whole row, including its group. Tokens restart per document and skip preexisting tokens.
4. Choose `policy full` (default), `policy complaint` or `policy financial`. The complaint task permits no raw entity fields. Financial extraction permits only SALARY, BALANCE, TRANSACTION_AMOUNT and LOAN_AMOUNT matching the Phase 4 monetary grammar. All direct identifiers and other annotated fields are masked under either task. Check financial labels and boundaries before allowing raw amounts. Unrecognized text remains unchanged. Typed placeholders reveal category and confirmed links.
5. Inspect `preview`, type `APPROVE`, check both views, then confirm with `YES`. Use `export` for a new UTF-8 text file or `quit` to discard. Changed spans and policies require another approval. Existing files are never overwritten. No token dictionary is saved. The terminal and any source input remain sensitive. Avoid recording, shared terminals or retaining scrollback.

Choose other fixtures with `--cohort calibration --index 0`. For supplied E15 output use `--input local.json` containing an object with text and predictions. Each prediction requires start, end and label. Include the original span text for mismatch checks. This mode trusts the caller's provenance and does not rerun inference. Use a new session for another document. The Python API also supports Review.replace_document, which discards previous spans and approval. Keep review objects local to one user and document. Approval is an application workflow, without authentication or enforcement against a caller who directly reads draft data.

## Reproduce development diagnostics

```bash
python -m src.phase5.evaluate
python -m pytest -q tests/phase5
python -m src.phase4.check
```

The last command runs the complete test suite with the existing sealed-path guard. The original Phase 4 archive remains unchanged. No local matching GLiNER weights were found in the project or Hugging Face cache. Live parity is unmeasured. Inference uses the original classifier plus cached neural candidates with document ID and file digest checks. No predictions are synthesized.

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
