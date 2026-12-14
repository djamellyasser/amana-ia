# DZ-PII-Bank-V2 · release audit

**50,000 synthetic documents were generated and checked.** The creation manifest records 40,000 training, 5,000 development and 5,000 sealed test documents. Each split has 12% empty messages and the requested 20/25/35/20 style proportions. Test counts come from generation. Verification reruns the generator in isolated temporary storage, checks manifest equality and compares both open splits byte for byte.

![Composition](../../results/v2/figures/04.png)

| Lexical measure | Resource inventory | Observed train | Observed train + dev |
|---|---:|---:|---:|
| Given-name forms | 684 | 523 | 614 |
| Surname forms | 810 | 625 | 730 |
| Full-name surfaces | Compositional | 30,391 | 32,297 |
| Geographic concepts | 62 | 49 | 56 |
| Profession concepts | 82 | 65 | 74 |
| Distinct numbered addresses | Compositional | 6,517 | 6,988 |

The inventory meets the requested lexical targets. Realized open splits fall below 80 distinct profession concepts and 58 geographic concepts because roots were reserved. The resource includes the historical 58-wilaya reference and four additional localities. No claim is made about realized coverage of every locality in the sealed test set. Counts distinguish script and spelling variants from concepts. The 30,391 training names derive from 2,665 distinct root pairs.

On development, 2,998/5,009 names, 1,064/1,752 locations, 258/424 occupations and 575/949 addresses are unseen. Canonical roots and contextual keys were checked against training. All four PERSON cells exceed 990 mentions. Of 5,000 messages, 608 repeat a typed surface and 551 contain multiple person strings. Transfers require distinct sender and recipient text.

Both open splits passed field, JSON, offset, ID, age and repeated-entity checks. Creation checks also covered all test rows before sealing. Linguistic adequacy and label completeness remain unreviewed. See [dataset card](../../docs/v2/dataset_card.md), [observed lexicons](../../results/v2/quality/realized_lexicon.csv) and [overlap](../../results/v2/quality/V2_overlap.csv).
