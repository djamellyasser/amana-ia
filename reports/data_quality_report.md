# Dataset audit and V2 priorities

**Decision.** V1 supports pipeline checks and controlled comparisons. Evidence for generalization to unseen names or naturally written requests requires a separate evaluation design. Severity describes research risk. CRITICAL blocks the associated claim, HIGH can strongly bias performance, MEDIUM calls for targeted review and LOW is a monitoring priority.

Train and dev match their published SHA-256 values. All 45,000 records parsed with zero structural violations across 212,027 mentions. No exact or NFKC/case/whitespace-normalized document duplicates occurred within or across splits. Structural consistency alone cannot establish semantic correctness.

| Issue | Evidence | Severity | Expected impact | Recommended correction | Priority |
|---|---|---|---|---|---|
| Unseen names cannot be evaluated | All 5,493 dev PERSON mentions use the same 308 strings as training | CRITICAL | Lookup can imitate generalization | Reserve disjoint full names and spelling families | P0 |
| Field cue dependence | 75 training contexts cover all dev mentions. At known starts, one preceding token predicts 21,339/23,665 labels | HIGH | Easy classification once localized | Hold out cue families, include implicit phrasing | P0 |
| Negative artifact | All 200 dev negatives and zero of 4,800 positives contain exactly two question marks. Training shows 1,600 versus zero | HIGH | Punctuation can identify negatives | Match lengths and punctuation, add ambiguous hard negatives | P0 |
| Narrow lexicons | 24 locations, 12 occupations and 484 addresses on dev, all seen in training | HIGH | Unknown-value recall unmeasurable | Expand regions, jobs and address composition | P1 |
| Numeric shortcuts | Every training NIN, NIF, RIP, RIB and card starts with zero. Each has only three digit-masked shapes | HIGH | Brittle formatting rules | Diversify safe simulations and separators, evaluate by format family | P1 |
| Email generation | 10,332 training emails share one digit-masked shape. All use example.org | HIGH | Domain shortcuts despite zero exact dev overlap | Vary local parts and reserved domains | P1 |
| Request reuse | 40 generator intent IDs per split. 1,751 dev documents share a training label sequence | MEDIUM | Repeated contexts simplify prediction | Split by author and phrasing family | P1 |
| Round amounts and loose field selection | All 1,256 dev salaries, 732 loan values and 1,812 transaction amounts are multiples of 100. 132 dev messages mention loans outside loan topics | MEDIUM | Unrepresentative combinations may bias classification | Review task-conditioned scenarios and amount precision | P2 |
| Repeated mixed greeting | Same bilingual opening in 2,012 training and 231 dev messages | MEDIUM | Possible style artifact. Naturalness unverified | Obtain independent native-speaker ratings | P2 |
| Exact duplication | No duplicate documents. Ten excess typed templates in training | LOW | Low direct copying risk | Retain duplicate checks in CI | P3 |

## Why disjoint templates are insufficient

The generator selects one request per language/topic/split, shuffles shared field labels and sometimes substitutes prose. Negative messages have a second question and an eight-digit reference. Independent extra fields explain why a non-loan message can carry a loan amount. Such cases need human review before rejection. Simulated identifiers have no established official validity or checksum guarantee.

There are 39,990 distinct typed training templates and 5,000 on dev, with zero exact shared templates. Untagged reference numbers survive replacement. Label sequences yield 28,660 and 4,302 unique structures with 1,078 shared, including the empty sequence. In a seeded 500-query sample, median nearest training cosine rises from 0.436 for normalized text to 0.704 after typed replacement. Maxima are 0.708 and 0.863. Neither screen found a pair at 0.90. This is sampled evidence.

All LOCATION mentions (810) and PERSON mentions were independently confirmed seen. Place and occupation reuse is plausible in practice. A complete lack of unseen values prevents estimating robustness. PHONE and EMAIL have zero shared exact strings despite repeated formatting. Consult [all 18 value comparisons](../results/quality/leakage.csv), [template counts](../results/quality/duplicates.csv), [nearest neighbors](../results/quality/near.csv), [field diagnostic](../results/quality/context.csv) and [artifact counts](../results/quality/artifacts.csv).

## V2 sequence

1. Freeze V1. Specify seen/unseen value strata, disjoint author and cue families and an independently authored, fictional evaluation slice across all variants and topics.
2. Include real-world writing variation through human-authored synthetic examples, punctuation-matched negatives, durations versus ages, operation dates versus births and ambiguous account roles. Keep unrelated reference numbers according to a documented policy.
3. Double-annotate blind, adjudicate disagreements, report exact span agreement and review repeated-entity links separately. Verify Unicode slices after edits.
4. Repeat the overlap, negative and cue probes before any fitting. Compare held-out family recall, document misses and utility after masking. Version corrections separately. No V2 files were generated.
