# Generation and reproduction

## Environment

Executed locally with the Phase 1 Python 3.14.4 environment, CPU, IPython and Matplotlib. The [runtime lock](../runtime-lock.txt) gives the measured dependencies. From the project root with the existing environment run

```bash
source .venv/bin/activate
python scripts/research/run_v2.py
python -m pytest -q
python scripts/research/verify_v2.py
sha256sum -c docs/v2/phase1.sha256
python -m src.v2.challenge challenge_v2/review_sheet.csv
```

For a new Linux environment with package access use

```bash
python3.14 -m venv "$HOME/.venvs/amanai-v2"
source "$HOME/.venvs/amanai-v2/bin/activate"
python -m pip install -r docs/runtime-lock.txt
```

Then use the same commands after activation. Run at the repository root without Python optimization. The runner only executes notebooks 04–08. Notebook 04 creates missing releases and reuses the manifest thereafter. The reproducibility test generates an isolated copy in a temporary directory and compares the creation-time manifest plus open-split bytes. No final test file is read. The written reports capture a single run. Latency will change. Keep completed review sheets outside the generator directory.

## Sampling design

Python Random(42) shuffles lexical rows before construction. Each fifth shuffled row is reserved, alternating dev and test. Both scripts, alternate spellings, prefixes and compounds follow the root. Names pair a given root with a different surname root. This blocks cross-partition reuse of the declared roots in the strict cohort. Shared productive prefixes such as Ben remain possible. Family IDs encode generator lineage, not verified real-world equivalence. Addresses vary by number, street family and layout. Each held-out address partition uses its own street families and layout.

Language and topic pairs, layout counts, negative flags and the allocation grid are shuffled independently. The nominal grid allocates 40% familiar and 60% reserved lexical draws, each split evenly across familiar and novel cue designs. Training draws use training resources exclusively. For familiar dev/test lexical values, sample exact strings already realized in training in the chosen script. Other values come from reserved pools. Financial values are sampled independently and their exposure is measured afterward.

Field versus narrative templates are assigned before rendering. Familiar templates use forward fields or prose. Novel dev and test use distinct prose columns or value-first layouts. Cue keys encode language, role, wording column and direction. Shared nouns, intents and service questions remain possible. A novel layout can retain a familiar field name. No claim is made that every token or every full template is disjoint.

Financial roles follow topic-specific lists. Loan amount requires a loan request and salary, with principal above monthly pay by construction. Transfers have two distinct participant surfaces. Repeated senders retain the same local entity ID. No ledger, creditworthiness or economic model is implied. Age is derived on 2026-01-01. Amounts use integer minor units, decimal commas or points, grouped spaces, explicit centimes and thousands. One dinar is 100 centimes in the generator. A thousand dinars is 100,000 centimes. Ambiguous local shorthand is excluded. Identifier sizes are heuristic simulations inherited from V1 with varied grouping and no checksum test. Email domains are limited to example.com, example.net and example.org.

## Geographic scope and provenance

The first 58 bilingual entries represent the requested historical wilaya reference set. The four additional locality names are Kouba, Hydra, El Harrach and Bab El Oued. Spelling variants are editorial. This is not a current administrative census. Sources for public names include the [Tourism Ministry directory](https://www.mta.gov.dz/annuaire/?lang=fr), [Treasury 2022 circulars](https://tresor.mf.gov.dz/wp-content/uploads/2024/12/Recueil-2022-FR-.pdf#page=93) and the [Algiers jurisdiction listing](https://premier-ministre.gov.dz/fr/document/ordonnance-n0-75-58-portant-code-civil-modifiee-et-completee#page=253). Only public place names were researched. No customer or corpus text was queried.

## Revision history

A pilot combined short generic negative snippets. A development artifact check prompted a revision using service fields and neutral shape-matched references. Pilot measurements are retained separately under results/v2/pilot. Its unopened test partition is excluded from the release. The final generator and seed reproduce release 2.0. Development informed this design, so all comparisons remain exploratory.
