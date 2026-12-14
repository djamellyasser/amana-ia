# Decision matrix · reporting cohort

**Use E4+C as the local research reference for an MVP demonstration with fictional data and mandatory review.** It has the best measured full-schema recall and lowest positive-document miss rate. Its 2,828 misses in 3,523 positive documents rule out unattended use. No pretrained model was measured, so this decision does not rank neural architectures.

| CPU experiment | Mean ms | P95 ms | Docs/s | Peak process MiB | Recall hits / 15,627 | Negative alarms / 477 |
|---|---:|---:|---:|---:|---:|---:|
| E1 | 0.059 | 0.106 | 16,921 | 88.2 | 4,367 | 200 |
| E2 | 0.093 | 0.185 | 10,798 | 88.2 | 5,106 | 15 |
| E3a | 0.034 | 0.068 | 29,256 | 101.0 | 2,597 | 29 |
| E3b | 0.188 | 0.354 | 5,318 | 102.0 | 2,597 | 29 |
| E4 | 0.293 | 0.541 | 3,409 | 103.2 | 7,703 | 44 |
| C | 0.019 | 0.043 | 52,207 | 87.2 | 3,258 | 0 |
| E2+C | 0.127 | 0.241 | 7,887 | 89.0 | 8,364 | 15 |
| E4+C | 0.328 | 0.588 | 3,047 | 104.5 | 9,687 | 44 |

C is fastest and covers only four classes. E3a is the fastest historical baseline. E2+C ties E4+C on unseen names and avoids 29 negative alarms while missing 1,323 more spans overall. E4+C is preferred when recall is prioritized. All measured systems fit the observed guest RAM. No neural deployment fit is established.

Workers ran in separate processes. Peak RSS is the process high-water mark through the relevant pass, including Python, corpus records, prediction capture and runtime overhead. The second cohort inherits the earlier high-water mark. Serialized bytes estimate CPU object footprint. Startup includes training-resource construction, about 5.76 seconds for E4+C. Cold and five-message warm-up timings come from calibration and are shared by both cohort rows. Interactive latency covers detect and prediction capture, excluding loading and scoring. The four-document API probe uses 128 messages and sequential calls, so it is not a vectorized throughput claim. CPU only, no CUDA synchronization required. No measured VRAM.

[Latency details](../../results/phase3/comparison/latency_metrics.csv) · [Language decisions](generalization_report.md)
