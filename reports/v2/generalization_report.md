# Generalization · separate exposure from cue style

E4 recall and signed gaps in percentage points. Seen membership is exact, typed and relative to the corresponding training split.

| Cohort | Seen | Unseen | Gap | Explicit | Implicit | Gap |
|---|---:|---:|---:|---:|---:|---:|
| V1 | 11,157/11,495 | 12,170/12,170 | −2.94 | 18,535/18,535 | 4,792/5,130 | +6.59 |
| V2 | 3,484/3,960 | 6,150/15,362 | +47.95 | 4,744/9,227 | 4,890/10,095 | +2.97 |
| Challenge | 72/73 | 241/985 | +74.16 | 91/91 | 222/967 | +77.04 |

![Recall slices](../../results/v2/figures/08.png)

The V1 unseen cohort contains no unseen PERSON, LOCATION, PROFESSION or ADDRESS mentions. Many unseen values are easy numeric strings. V1’s negative aggregate gap therefore gives no evidence for novel-name recognition. Challenge explicit fields are concentrated in structured identifiers. Its large style gap is confounded by class mix.

## V2 crossed analysis

| Exact exposure and cue design | E4 all labels | E4 PERSON |
|---|---:|---:|
| Seen, familiar | 1,795/1,980 | 1,016/1,016 |
| Seen, novel | 1,689/1,980 | 995/995 |
| Unseen, familiar | 3,368/7,748 | 0/1,513 |
| Unseen, novel | 2,782/7,614 | 0/1,485 |

For PERSON the gap is 100 points for both cue conditions. All unseen lexical entries use reserved families. E4 recovered 0/4,895 across the four held-out lexical classes. This release does not isolate spelling-only novelty from new roots within the main V2 unseen group. The provisional challenge shows a spelling benefit for locations separately. Future comparisons should keep exact exposure, canonical identity and template family distinct.

[Every experiment and stratum](../../results/v2/generalization/strata.csv) includes numerators, denominators and undefined values for empty groups.
