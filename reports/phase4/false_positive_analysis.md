# Error analysis and correction priorities

E10a had 3,298 reporting FP. PERSON accounted for 2,560, yielding 58.48% precision when rounded from 3605/6165. E15 retained 3,959 correct PERSON with 72 FP, or 98.21% precision. Multi-token review can still remove legitimate single names. The schema targets full names.

The overlapping probes in fp_probes.csv found 235 of 374 calibration PERSON FP and 1,757 of 2,560 reporting PERSON FP were tokens occurring at least ten times in negative training text. Of the reporting PERSON errors 589 were French title-case strings, 637 occurred in Arabizi, 612 had multiple words and three matched greeting cues. No location error contained the limited organization cues probed. This does not rule out organization ambiguity. E15 uses recurring neutral clauses from training and reviews singleton names. No reporting vocabulary was added.

The disjoint FP taxonomy prioritizes cross-type and boundary overlap before lexical cues. E10a produced 277 Arabic-script boundary errors versus E15's 111. E15 had 318 cross-type overlaps, 509 remaining semantic errors without a more specific marker and 15 numeric/contact errors. Arabizi accounted for 348 of 1,014 reporting FP. These heuristics describe surface patterns, not adjudicated causes. Shape-only recognition proposed 103 spurious birth dates, 72 ages and 93 cards. Context validation removed these at a recall cost.

1. Address missing card formats and uncovered text first. Review raw numeric runs including rejected ones.
2. Collect OTHER monetary examples, especially published prices. Rules abstained on six of six independent constructed examples. Logistic regression abstained on none. Investigate loan and salary swaps in multi-amount messages.
3. Audit location ambiguity, Arabic boundaries and Arabizi contexts with native speakers. Sample negative messages as well as flagged ones.
4. Measure review burden. Reporting had 26,864 rejected nonduplicate candidate events, often repeated windows. Group them by offsets for human review while retaining provenance. This count is not a count of distinct mistakes.
