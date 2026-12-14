# Audit of the Kaggle worker

The content-addressed import is 446269bb8794280d. All 18 status records were completed. Both cohorts for all systems matched archived exact counts. The expanded model was the selected dependency for E8, E10 and E10a. Replay reproduced every saved span with its source, score and offsets in order.

The GLiNER backend used non-flat inference at 0.199999, mapped prompt strings and dropped generic bank accounts. Its checkpoint reports 1,956 unmapped account candidates in aggregate. There is no per-document pre-mapping stream. The files called raw contain mapped window hits, including duplicates. Serialization retains offsets and source and omits text. Reconstruction uses the authenticated document and ID. No scores below the cache floor were reconstructed.

The E6B threshold was 0.70. The first greedy merge prioritizes length before start and label. In kaggle_phase3b/portable/worker.py the combine function deliberately restricts neural hits to SEM. The second merge ranks regex above GLiNER, normalized dictionary and finally unlisted cues. Same-label duplicates, identical offsets with different types and other intersections have distinct outcomes. The gate precedes this merge, so the missing labels cannot be attributed to overlap or serialization.

## Reporting counterfactual

The gate blocked 1,550 E6B hits. Net changes below include displacement and apply to the *whole* system when opening all labels together.

|Label|Blocked|Additional TP|Additional FP|
|---|---:|---:|---:|
|AGE|209|107|17|
|DATE_OF_BIRTH|234|164|13|
|PHONE|772|0|162|
|EMAIL|44|0|7|
|CARD_NUMBER|5|0|5|
|SALARY|5|0|5|
|LOAN_AMOUNT|164|89|73|
|BALANCE|77|51|22|
|TRANSACTION_AMOUNT|40|37|0|

One correct ADDRESS was displaced. Keeping contextual checks for phone, email and card formats is justified. Salary contributed little at this operating point. Birth dates, ages, loans, balances and transfers demonstrate the cost of a blanket exclusion. This evidence concerns the historical system. Dedicated extraction changes the marginal utility.

[Complete flow](../../results/phase4/candidate_flow.csv) · [Reporting figure](../../results/phase4/figures/15_flow.pdf) · [Historical replay](../../results/phase4/historical_check.csv)
