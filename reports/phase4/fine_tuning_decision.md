# Transformer decision

No large model was trained. The benchmark does not establish that fine-tuning is necessary or sufficient. The historical E7 and E7d systems reached reporting F1 of 33.77% and 25.54% with limited label coverage. A full-schema XLM-R experiment could be informative later. Immediate investment in a new XLM-R pipeline is difficult to justify before correcting missing formats and collecting realistic data.

Keep expanded GLiNER as the first adaptation candidate. Removing its proposals reduces challenge recall from 807/1058 to 473/1058. This establishes the usefulness of the frozen model on these documents. It does not measure incremental benefit from tuning. Focus an eventual controlled pilot on address, profession, multi-token boundaries and unseen names. Compare a frozen adapter with the same prompts and inference budget on new adjudicated groups. Include common non-sensitive prices, durations and references as hard negatives.

Before committing compute, verify live versus cached offsets, score distributions, throughput, peak memory and review workload. Freeze new selection criteria on a separate human calibration set and reserve untouched evaluation data. Neither model can compensate automatically for an upstream card grammar that never proposes a matching shape.
