# Experiment log

Run on WSL with CPython 3.14.4, Intel Core i7-10850H, 12 available logical CPUs and 7.6 GiB guest memory. Host RAM and GPU model could not be established. NVML reported GPU access blocked by the OS. nvcc was absent. No GPU workload ran.

Existing project environments elsewhere under the home directory were left alone. PyPI DNS resolution failed. Cached wheels supplied the analysis dependencies, pytest, IPython, ipykernel, nbclient, nbformat and JupyterLab in /tmp/dz42. The jupyter metapackage, seaborn, arabic-reshaper and python-bidi were unavailable offline. Matplotlib 3.11 provides native Arabic shaping, verified visually. Socket creation returned PermissionError 1, so the runner uses IPython directly with disabled persistent history. No Jupyter server is required.

| Run | Inputs | Output |
|---|---|---|
| Profile | train and dev independently | counts, distributions and figures |
| Audit | training dictionaries, dev queries | overlap, structural checks and cue probe |
| E1 | text only | generic shapes, no field names |
| E2 | text only | lexical context and generic phone/email fallback |

The configuration separates generic patterns, contextual cues and format assumptions. Field vocabulary reflects inspection of the generator, including dialect spellings. Numeric assumptions include 15 digits for NIF, 18 for NIN, 20 for RIP/RIB and 16 for cards. Only the cues distinguish the two 20-digit roles. No checksums, official validity, fixed initial zero, fixed email domain or topic priors are used. E1 treats generic dates as birth dates and durations as ages, and requires a key word inside a CCP value. E2 gates ambiguous forms by adjacent cues. The first matching rule wins each overlap, in JSON order with context first. Results are sorted by span. The development comparison is descriptive. The rule set was left unchanged after observing salary errors.

Timings use perf_counter_ns around detect only, one sequential pass per detector with construction excluded. The primary comparison includes every schema class. The common six-label comparison isolates changes on shared coverage. The 14-label E2 score and six-label E1 score answer different questions.
