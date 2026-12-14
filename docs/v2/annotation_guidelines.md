# Span guide

Use [V1 boundaries](../dataset/GUIDELINES_AR.md) and the unchanged schema. Work on original logical Unicode code points with zero-based start and exclusive end. Do not normalize before annotation. Cover every mention separately, including signatures. Link equal strings of one class locally, starting at one. Different spellings are separate values. Do not infer identity across files.

Mark complete person names without titles, locations separately from numbered addresses, and occupations or work domains. Age includes its unit. Mark a date only when it denotes birth. Exclude loan terms, processing dates, service codes and application references. A word expressing happiness is not a place. Never annotate a pronoun as a person.

Keep private phone and email strings, internal number grouping, CCP key, currency, decimal marks, thousand words and centime units. Assign SALARY, LOAN_AMOUNT, BALANCE or TRANSACTION_AMOUNT by meaning. Keep NIN, NIF, RIP, RIB, CCP and CARD_NUMBER distinct by role. Product codes and public rates are out of scope. Flag insufficient context for adjudication. Empty rows require an explicit empty list.
