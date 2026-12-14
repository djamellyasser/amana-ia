# Reproducing the experiment

Run from the repository root after obtaining the matching Phase 3B archive and Phase 4 model artifacts from the project maintainer. This research export also requires legacy detectors, the schema, training and development files, challenge development inputs, Phase 3 partition lists, Kaggle import utilities, and the export manifest. These generated/local artifacts are not part of this public checkout. Keep sealed data inaccessible. Do not run Python with optimization enabled. Do not deserialize joblib files from untrusted sources.

For a clean Linux CPython 3.14 environment with package access, run

```bash
python3.14 -m venv /tmp/amanai-p4
source /tmp/amanai-p4/bin/activate
python -m pip install -r configs/phase4/requirements.txt
bash scripts/research/run_phase4.sh
```

With those matching artifacts present, the run script uses one CPU thread per BLAS/OpenMP pool, validates the archive before import and rechecks any existing import. It reruns calibration and the small role models, then measures the frozen configuration. It replaces only Phase 4 generated outputs. Results are tied to the imported manifest. No GPU is needed.

For diagnostics alone with previously fitted local artifacts and frozen configuration, run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m src.phase4.preflight
python -m src.phase4.evaluate
python -m src.phase4.notebooks
python -m src.phase4.check
```

The analysis notebooks consume the experiment tables, run computations and checks and embed their figures through IPython capture. The numerical runners live in src/phase4. Markdown reports describe the frozen run and are not regenerated from changing inputs. CSV ratios are fractions. Latency, memory, notebook cell identifiers and compressed file digests may vary. Historical files are only imported or read. The local trained model is duplicated under its component name E14b and its stable detector filename, so the archive retains only the stable filename plus E14c.
