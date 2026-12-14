# AmanAI · Phase 3B on Kaggle

1. Extract the complete package on your computer. From the project root run `python3 kaggle_phase3b/verify_package.py`. Keep the original notebook and input together. The notebook pins the input manifest.
2. Create a private Kaggle Notebook. Select a GPU accelerator such as T4 if offered and enable Internet for public packages and model files. Check GPU availability in section 1.
3. Create a private Kaggle Dataset from **AmanAI_Phase3B_Input.zip** alone. Preserve the name if stored as a ZIP. Automatic extraction is supported. Only synthetic training, development and provisional challenge records are included.
4. Import **AmanAI_Phase3B_GPU_Benchmark.ipynb** through the notebook File menu. Attach the dataset with Add Input. Recheck accelerator and Internet after import. Run All. No source changes or tokens are required.
5. Section 2 shows separate worker dependencies. If installation fails, check Internet, disk, installed torch and the pip error tail. Restart with a fresh GPU session if necessary. A missing spaCy language package affects the corresponding Presidio worker. Inspect each status before interpreting tables. CUDA memory errors reduce batch size. CPU fallback can be slow.
6. Check the baseline deltas before reading neural scores. Compare the same cohort and label scope. Calibration alone selects thresholds and the neural component. Challenge scores are diagnostic. Timings from different machines and hybrid merge-only times are not equivalent. Model downloads use the public revision resolved at execution. Exact commits and dependency versions are recorded. Changes can invalidate checkpoints.
7. Save **AmanAI_Phase3B_Results.zip** from /kaggle/working after completed stages, especially before ending a session. For recovery, attach your own saved results as a second private input, zipped or extracted, alongside the original input. Run All again. Allow Internet for revision checks. Only compatible completed experiments resume. A worker interrupted mid-run restarts. A lost unsaved session cannot be restored.
8. Download the final ZIP via the last cell or saved notebook Output. Inspect experiment_manifest.json for failed or skipped workers. Plots require measured data. Keep only trusted archives. Hashes check integrity, not authorship.
9. From the original repository root run the following command, adjusting the download path.

```bash
python3 kaggle_phase3b/import_results.py ~/Downloads/AmanAI_Phase3B_Results.zip --repo .
```

The importer verifies the manifest against this release, checks file hashes and writes a distinct run under results/phase3b/. Existing destinations are rejected. The original data, partitions and Phase 3 results remain unchanged.
