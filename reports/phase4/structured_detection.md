# E14F · structured identifiers

Recognize maximal grouped numeric runs and inspect digit count. Dates must parse as calendar dates. Age requires a unit and a personal cue, with duration exclusions. Context checks accept preceding labels and reversed fields. Shared 20-digit shapes initially propose both RIB and RIP. No generic GLiNER account was relabeled. Length and separators are corpus heuristics. Official checksum verification was unavailable for all types.

|Reporting label|Shape TP / FP|Context TP / FP|Gold|
|---|---:|---:|---:|
|CARD_NUMBER|603 / 93|582 / 0|603|
|DATE_OF_BIRTH|449 / 103|344 / 0|449|
|AGE|316 / 72|296 / 0|316|
|CCP|380 / 0|380 / 0|380|
|RIB|509 / 442|509 / 0|509|
|RIP|365 / 586|365 / 0|365|
|NIN|708 / 87|708 / 0|708|
|NIF|130 / 96|130 / 0|130|

The final non-overlap pass can remove additional hits. E14F has no email detector. The complete system's structured scope includes phone and email. Its reporting recall was 6,587/6,733 and challenge recall 231/280. Challenge card recognition failed at the shape stage itself, 0/45 before contextual filtering. Changes require new training or calibration examples with independently reviewed boundaries. See format_metrics.csv for denominators and missing checksum fields.
