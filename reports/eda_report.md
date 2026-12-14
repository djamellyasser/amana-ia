# Corpus profile · 45,000 open documents

Each split has five equally represented language variants and eight equally represented topics. Each language contributes 8,000 training and 1,000 development messages. Each topic contributes 5,000 and 625 respectively. Uniform sampling limits conclusions about service traffic.

| Measure | Train | Dev |
|---|---:|---:|
| Documents, all verbatim unique | 40,000 | 5,000 |
| Mentions | 188,362 | 23,665 |
| Distinct value strings | 103,582 | 15,376 |
| Mean mentions | 4.709 | 4.733 |
| Range | 0–10 | 0–10 |
| Negative | 1,600 | 200 |
| Repeated typed value | 8,647 | 1,070 |
| Multiple distinct PERSON strings | 4,800 | 600 |
| Characters, mean / median / P95 | 186.76 / 186 / 273 | 192.79 / 193 / 279.05 |
| Whitespace words, mean / median / P95 | 33.59 / 33 / 52 | 33.93 / 34 / 52 |

![Length by language](figures/box.png)

Transfer requests average 236.4 characters and 6.31 mentions on dev. Statements average 167.3 characters and 4.20 mentions. French is longest on average across dev variants at 210.2 characters. Script mixing occurs in all 1,000 mixed messages, 585 Darija and 296 standard Arabic messages. Emails and field abbreviations can trigger this heuristic. Dev lexical type-to-token ratios range from 0.150 to 0.172. Numeric tokens and sample sizes limit comparisons.

![Label shares](figures/entity.png)

PERSON leads with 43,969 training mentions versus 5,982 LOAN_AMOUNT mentions, a 7.35-fold range. Dev has 5,493 versus 732, a 7.50-fold range. Only 308 distinct names occur in training. PERSON appears in 3,823 dev documents, including 1,510 with TRANSACTION_AMOUNT. Cross-document value reuse and within-document repetition have different implications for generalization and pseudonym consistency.

See [length percentiles](../results/eda/lengths.csv), [script counts and vocabulary](../results/eda/language.csv), [label diversity](../results/eda/entity.csv), [topic profile](../results/eda/topic.csv) and [co-occurrence](../results/eda/cooccurrence.csv).
