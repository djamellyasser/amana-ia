# Research artifact availability

Research notebooks, source code, configuration, synthetic training/development corpora, and written reports are versioned in this repository. The reports describe frozen experiments and should be read as historical findings; running notebooks may regenerate ignored outputs under `results/`.

Generated CSV/JSON/figure outputs, review sheets, sealed test splits, downloaded model caches, and trained model weights are not published here. Some historical reports link to those local output paths. The checksum list in `docs/v2/phase1.sha256` retains their recorded hashes; the corresponding `results/` files must be present to verify those entries.

The current Phase 5 UI uses its small, checked-in fictional fixture and E2 CPU rules without research artifacts. Optional GLiNER proposals require the configured checkpoint to be fetched locally. Reproducing the historical E15 Phase 3B/Phase 4 pipeline requires matching prediction exports, partition manifests, and the fitted role classifier. Request the matching artifact bundle from the project maintainer or follow the research reproduction guides. Do not use sealed test data for calibration or select arbitrary model revisions when reproducing a frozen experiment.
