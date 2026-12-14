# AmanAI

AmanAI is a local prototype for protecting sensitive information in multilingual Algerian financial documents before AI use. It brings together hybrid entity detection, human review, task-aware pseudonymization, and explicit approval before protected text is exported.

The C4 challenge is to identify and protect personal and financial information in Algerian Arabic, French, Darija, Arabizi, and mixed-language documents. Research phases also benchmarked synthetic corpora and detection systems. Research scores describe span detection; they do not measure how much sensitive information remains visible after pseudonymization.

## Review workflow

1. Paste one document into the loopback-only review app, or load the included fictional demo.
2. Run local E2 rules. Optional GLiNER proposals can be enabled when their dependencies and checkpoint artifacts are available.
3. Inspect the entire original, then add, edit, link, or remove spans. Text stays in the local process.
4. Choose Full, Complaint, or Financial policy. Financial policy retains only validated monetary spans with supported financial labels; unrecognized text stays unchanged.
5. Inspect the preview and approve it explicitly. Only then can the protected text be downloaded. The app does not save a mapping from source values to pseudonyms.

The included browser and terminal demos use a tiny, checked-in fixture with stored illustrative predictions. Those predictions are not E15 benchmark output and the scenario is not an evaluation cohort. Live GLiNER inference requires locally installed model packages and weights. Reproducing the E15 research pipeline additionally requires the Phase 3B prediction export and Phase 4 classifier artifacts; those generated files are intentionally not in this repository. The historical [Phase 3B package guide](kaggle_phase3b/README_KAGGLE_EN.md) and [Phase 4 reproduction notes](reports/phase4/REPRODUCE.md) describe the research workflow. Obtain the matching archived export and model artifacts from the project maintainer, or regenerate them using those instructions and the published configuration before attempting E15 replay.

## Prerequisites and setup

Use CPython 3.14 and a virtual environment. From the repository root:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-app.txt
```

The local review interface uses the Python standard library plus `regex`; it does not need model weights to load the included demo or use its E2 CPU rule path. To run the complete research test suite, install the additional project dependencies too:

```bash
python -m pip install -r requirements.txt
```

## Run the fictional demo

Smoke-test the fixture without opening a browser or writing a file:

```bash
python -m src.phase5.demo --simulate
```

Launch the review UI:

```bash
python -m src.phase5.gui --port 8765
```

Open <http://127.0.0.1:8765>, choose **Load fictional demo**, and inspect the French complaint. The stored fixture proposes “Amine Benali” but deliberately omits the card number. Select `2843  2674  7435  2337`, add it as `CARD_NUMBER`, choose a policy, inspect the preview, confirm review, approve, and download. This is a scripted fictional workflow, not a human study or a claim of E15 performance.

The app binds to loopback and keeps the document in memory. The approval screen is a local prototype workflow, not authentication, access control, or a guarantee that all sensitive spans were found. Review the entire source before approving an export.

## Tests

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

After installing the full project requirements, run only the local review tests with:

```bash
python -m pytest -q tests/phase5
```

The Phase 4 reproduction suite needs the matching Phase 3B exports, Phase 4 model files, and sealed-data guard described in [Phase 4 reproduction](reports/phase4/REPRODUCE.md). The public repository does not include those generated artifacts or sealed test sets.

## Research and evaluation

The committed corpora are synthetic training and development cohorts. Reports use previously studied development cohorts; the Phase 4 “challenge” cohort is provisional and has been examined during development. Results are exploratory and are not an independent or sealed evaluation. Phase 5 exposure and utility figures include scripted review and must not be read as human-review outcomes. See [research artifact availability](docs/research-artifacts.md) for generated files that are intentionally not published.

Detection precision, recall, and F-scores measure span matching. They do not measure residual exposure after pseudonymization. Post-protection exposure depends on missed spans, boundary errors, policy choices, and unrecognized sensitive text. See the [Phase 5 report](reports/phase5/README.md) for its denominators and limitations.

## Repository map

| Path | Purpose |
|---|---|
| `src/phase5/` | Local review app, pseudonymization, demo, and web UI |
| `src/detection/`, `src/phase4/` | Detectors, fusion, structured identifiers, and financial classification |
| `configs/`, `schema.json`, `stats.json` | Shared labels, detection policy, thresholds, model prompts, and dataset statistics |
| `tests/`, `tests/fixtures/` | Unit tests and fictional app fixture |
| `data/`, `data_v2/`, `resources/` | Synthetic training/development cohorts and generation resources; sealed test splits excluded |
| `notebooks/`, `kaggle_phase3b/` | Research notebooks and Phase 3B tooling |
| `scripts/dataset/` | Dataset-only generation and validation tools |
| `scripts/research/` | Research runners, verification tools, and reproduction shell commands |
| `reports/`, `docs/` | Findings, methods, evaluation notes, artifact availability, and reproduction guides |

## Research references

- [Phase 4 findings](reports/phase4/research_findings.md) and [E15 inference contract](reports/phase4/hybrid_system.md)
- [Phase 3B benchmark guide](kaggle_phase3b/README_KAGGLE_EN.md)
- [V2 dataset card](docs/v2/dataset_card.md) and [evaluation protocol](docs/v2/evaluation_protocol.md)
- [Arabic dataset guide](docs/dataset/README_AR.md) and [Arabic annotation guidelines](docs/dataset/GUIDELINES_AR.md)
- [Phase 5 evaluation and limitations](reports/phase5/README.md)
- [Research artifact availability](docs/research-artifacts.md)
- [Arabic UI demo guide](docs/phase5-gui-ar.md) and [English UI guide](docs/phase5-gui.md)
- [Methodology](docs/methodology.md) and [experiment log](docs/experiments.md)
