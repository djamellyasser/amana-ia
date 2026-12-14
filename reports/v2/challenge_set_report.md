# Independent development challenge · provisional

The challenge holds 500 distinct texts, 100 per variant. Fifty are individually AI-composed and 450 are generated from ten independently written scenario families with five language realizations and nine variants each. No V2 templates or lexical pools were imported. The same AI authored both resources, so independent source wording does not imply independent human authorship.

There are 1,058 gold mentions in 400 positive texts and 100 negatives. The set contains 93 messages with repeated typed values and 53 with multiple person surfaces. All 386 PERSON mentions are unseen relative to V2 training. Sixteen labels appear. NIN and NIF have no gold examples. AGE, DATE_OF_BIRTH and CCP each have only one. Macro F1 therefore has limited interpretability.

Repeated scenarios include payment disputes with pronouns, ambiguous dates, salary phrasing, delivery addresses and similar names. The generated negatives concentrate on dates, terms and reference codes. E1 triggered on 94/100 negatives. E4 triggered on 10/100. These rates describe a deliberately difficult mix.

**No human review has occurred.** The [blank review sheet](../../challenge_v2/review_sheet.csv) exposes only IDs, text and review fields. Keep the gold JSONL and sidecar away from reviewers. The agreement script returned zero paired rows and undefined agreement. [Review procedure](../../challenge_v2/annotation_guidelines.md) · [Statistics](../../challenge_v2/challenge_statistics.json)
