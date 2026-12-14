# AmanAI · C4 research baseline

This phase measures synthetic Algerian banking messages before any model training. Start with [findings](reports/research_findings.md), the [Arabic summary](reports/summary_ar.md) or the [original dataset guide](README_AR.md). No masking or external inference runs here.

## Reproduce on Linux or WSL

From a network-enabled installation environment with CPython 3.14 and venv, run the following. Installation retrieves packages only. Analysis is local and can run offline.

```bash
cd ~/projects/amana-ia
python3.14 -m venv "$HOME/.venvs/amanai"
source "$HOME/.venvs/amanai/bin/activate"
python -m pip install -r requirements.txt
python -m pytest -q
python run_notebooks.py
python verify_outputs.py
```

For the measured environment, activate `/tmp/dz42/bin/activate` instead and skip installation while that temporary directory exists. [Runtime lock](docs/runtime-lock.txt) captures the offline packages. Use the lock instead of requirements.txt to replicate that subset on Linux. The full requirements include optional packages unavailable in this sandbox.

The runner executes the three trusted notebooks in order through IPython in-process and saves rich outputs. It refreshes CSV, JSON and 300 DPI figures. Written interpretations are a snapshot of the reported run. Timings vary. For interactive work use JupyterLab and the environment's Python kernel.

| Notebook | Supporting material |
|---|---|
| [Corpus profile](notebooks/01_EDA.ipynb) | [EDA report](reports/eda_report.md) and results/eda |
| [Quality audit](notebooks/02_Data_Quality_Audit.ipynb) | [Audit and V2 plan](reports/data_quality_report.md) and results/quality |
| [Regex comparison](notebooks/03_Regex_Baseline.ipynb) | [Baseline](reports/regex_baseline_report.md) and results/regex |

Read [methods](docs/methodology.md) and the [experiment log](docs/experiments.md) before comparing models. Leave the original scripts untouched. Importing generate.py rewrites the corpus. Running validate.py reads the sealed split and rewrites metadata. Neither is part of this workflow. Preview records are excluded.

## AmanAI Phase 5 local review

Run `python -m src.phase5.gui` from the repository root in the project Python environment, then open [the local review interface](http://127.0.0.1:8765). See the [GUI workflow and Arabic demo script](docs/phase5-gui.md).
