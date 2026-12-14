# Phase 5 local review guide

AmanAI is a local prototype. The review server binds to `127.0.0.1`, holds one document in memory, and writes no review log. Keep the browser on the same machine and avoid shared terminals or screen recordings.

## Install and launch

From the repository root, install the project requirements and start the browser UI:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.phase5.gui --port 8765
```

Open <http://127.0.0.1:8765>. The local app does not need model weights to display the included fictional demo or run E2 CPU rules. The **Load fictional demo** action reads the stored predictions in `tests/fixtures/fictional_transfer.json`; these illustrative predictions are deliberately incomplete and are not E15 results.

## Repeatable fictional scenario

The fixture is a French complaint from fictional customer Amine Benali. It includes an amount and a card number. Its stored prediction covers the name and omits the card, so a reviewer can exercise manual correction. In the browser:

1. Load the fictional demo and inspect the original. Confirm the card number remains visible in the preview.
2. Select `2843  2674  7435  2337` in the original and add it as `CARD_NUMBER`.
3. Choose Full, Complaint, or Financial. Review the policy result; Financial only retains supported validated monetary spans.
4. Inspect the entire original and preview, check the confirmation box, approve, and download the protected text.

For a no-write terminal smoke test:

```bash
python -m src.phase5.demo --simulate
```

To interact with the terminal reviewer using the fictional fixture:

```bash
python -m src.phase5.demo
```

The terminal reviewer requires a private interactive terminal. Offsets are zero-based, half-open Unicode code-point offsets; browser selections are converted from UTF-16 positions. The UI supports RTL content through `dir="auto"`, span selection and correction, repeat linking, policy changes, and explicit approval before export.

## Detection modes and artifacts

The UI demo uses checked-in fixture predictions. **Analyze document** runs local E2 regex rules immediately. It can add GLiNER proposals when the compatible Phase 3 model configuration and local weights are available. If those artifacts are missing, the app reports the E2 fallback; manual review and export remain available. The `E15 guard_recall` research result is not the default live detector.

GLiNER and other neural model weights are not stored in Git. Phase 3 checkpoint configuration is in `configs/phase3.json`; the optional acquisition utility can fetch configured checkpoint files in a network-enabled environment:

```bash
python -m pip install -r requirements-phase3.txt
python -m src.phase3.optional fetch gliner
```

Live E15 parity also needs the matching Phase 3B prediction/configuration export and the Phase 4 classifier artifacts under the local `results/` and `models/` paths. They are intentionally excluded from this public checkout. Obtain a matching archived artifact bundle from the project maintainer or regenerate it following [Phase 3B tooling](../kaggle_phase3b/README_KAGGLE_EN.md) and [Phase 4 reproduction notes](../reports/phase4/REPRODUCE.md). Do not substitute arbitrary checkpoint revisions for a frozen experiment.

## Review and export behavior

Each document starts a fresh in-memory review. Add or edit a span by selecting text and choosing a label. Resolve overlaps before approval. Repeated spellings are separate identities unless a reviewer links them. A policy change or span edit clears approval. Preview is a draft; export is allowed only after the reviewer confirms they checked both the complete original and the protected preview. Exports are downloads and are not written to the repository. Existing terminal output files are never overwritten.

The prototype has no user authentication, multi-user isolation, or server-side audit trail. The person reviewing remains responsible for finding missed information. A detector score is not a measurement of residual exposure after pseudonymization. See the [Arabic walkthrough](phase5-gui-ar.md).

## Research results

The Phase 5 tables use synthetic development cohorts, previously studied examples, and scripted review. They do not measure human-review performance or an independent sealed evaluation. See [Phase 5 evaluation notes](../reports/phase5/README.md) for cohort sizes, denominators, and limitations.
