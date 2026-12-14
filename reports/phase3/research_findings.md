# Phase 3 · what the evidence establishes

**Partial execution.** Eight CPU controls completed strict evaluation. Presidio, GLiNER, XLM-R, DistilBERT and neural fusions could not run. No model revision, threshold effect, neural timing or neural comparison was fabricated. [Inventory and blockers](model_inventory.md)

## Integrity and cohorts

The [saved Phase 2 metrics](../../results/v2/generalization/overall_metrics.csv) confirm full-development E1, E2, E3a, E3b and E4 micro F1 of 42.98%, 49.49%, 28.63%, 28.63% and 66.11% on 19,322 mentions. E4 scored 99.28% on 23,665 V1 dev mentions. Saved [strata](../../results/v2/generalization/strata.csv) confirm 0/2,998 unseen names and 0/4,895 reserved lexical mentions. E4 missed at least one entity in 3,935/4,400 positive V2 messages and 393/400 challenge positives.

The new experiment uses 12 entire V2 template groups for calibration and 52 disjoint groups for reporting. Seed 42 samples candidate assignments and minimizes imbalance in language, topic and empty-document counts at exactly 1,000/4,000 documents. All 18 classes occur on both sides. [IDs and SHA-256](../../results/phase3/partitions/manifest.json). Reporting includes 15,627 mentions in 3,523 positive messages, plus 477 negatives. The unreviewed diagnostic has 1,058 mentions, 400 positives and 100 negatives. These are different cohorts. Only three data files were read. No metadata or gold spans entered detect. V2 training supplied dictionaries, recurring cues and scorer exposure counts.

## Measured results

| System | Reporting TP / FP / FN | Micro F1 | Challenge TP / FP / FN | Micro F1 |
|---|---|---:|---|---:|
| E1 | 4,367 / 464 / 11,260 | 42.69% | 144 / 96 / 914 | 22.19% |
| E2 | 5,106 / 95 / 10,521 | 49.03% | 231 / 0 / 827 | 35.84% |
| E3a | 2,597 / 51 / 13,030 | 28.42% | 72 / 10 / 986 | 12.63% |
| E3b | 2,597 / 51 / 13,030 | 28.42% | 82 / 10 / 976 | 14.26% |
| E4 | 7,703 / 146 / 7,924 | 65.62% | 313 / 10 / 745 | 45.33% |
| C | 3,258 / 0 / 12,369 | 34.50% | 1 / 1 / 1,057 | 0.19% |
| E2+C | 8,364 / 95 / 7,263 | 69.45% | 232 / 0 / 826 | 35.97% |
| E4+C | 9,687 / 146 / 5,940 | 76.10% | 314 / 10 / 744 | 45.44% |

Strict matching intersects multisets of label and original start/end per document. Micro F1 divides twice TP by twice TP plus FP plus FN. Undefined metrics are blank. Macro averages defined class F1, retaining unsupported classes with gold. Common scopes use PHONE+EMAIL for E1/E2 and PERSON+LOCATION for lexical systems. Only compare rows with identical scope labels. Miss rates are relative to positives in scope. Negative FPR always describes the full detector on originally empty documents. Scores do not measure privacy after masking.

## Research answers

1. Pretrained recognition of unseen names remains unknown. Cue lookup recovered 1,308/2,467 reporting names and 1/386 challenge names.
2. CPU cue fusion added 1,984 strict hits to E4 on reporting. The neural increment is unknown.
3. E4+C led all five reporting variants. Darija had the lowest recall at 1,837/3,092. [Per-language and per-label analysis](generalization_report.md)
4. Implicit-proxy recall improved from 5,090/9,866 to 6,270/9,866 with C. No neural context effect is established.
5. E4+C is the recall-first research choice. E2+C lowers negative alarms. [Runtime comparison](model_selection.md)
6. [Fine-tuning remains premature](fine_tuning_decision.md). Complete frozen benchmarking before deciding.

## Reproduce locally

From the repository root use the existing CPU environment. The first command group reruns all available workers. To rebuild executed notebooks from stored scores alone use `python scripts/research/run_phase3.py --notebooks`.

```bash
source .venv/bin/activate
python scripts/research/run_phase3.py
bash scripts/research/phase3_tests.sh
python scripts/research/verify_phase3.py
```

The test script deselects six legacy cases because they access V1 data, extra metadata, review sheets or regeneration fixtures outside this phase's allowed inputs. The remaining tests and an independent hash check cover the authorized files. Tests exercise deterministic span logic and calibration rejection, not unavailable model weights.

For optional CPU inference, the following network-enabled setup is a proposed recipe, unverified in this sandbox. Keep the original environment unchanged. Download public checkpoints before any dataset processing. On subsequent fetches the lock retains the chosen commit. DistilBERT is an optional smaller alternative. Presidio packages are installed separately from the data.

```bash
python3.12 -m venv "$HOME/.venvs/amanai-phase3"
source "$HOME/.venvs/amanai-phase3/bin/activate"
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-phase3.txt
python -m spacy download en_core_web_lg
python -m spacy download fr_core_news_sm
python -m src.phase3.optional fetch backbone gliner xlmr distil
python -m pip freeze > results/phase3/runtime/optional-packages.txt
python scripts/research/run_phase3.py
bash scripts/research/phase3_tests.sh
python scripts/research/verify_phase3.py
```

Optional workers run sequentially in separate offline CPU processes, batch one. Select from calibration only before reporting, with a separate four-document serial API probe. A failure leaves that system unscored. Inspect [status](../../results/phase3/runtime/status.json) after running. Written reports are a snapshot. See [Presidio](presidio_report.md), [GLiNER](gliner_report.md), [XLM-R](xlmr_report.md), [fusion](hybrid_ai_report.md), [ablation](ablation_study.md) and the [Arabic summary](summary_ar.md).
