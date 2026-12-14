# DZ-PII-Bank-V2 · Dataset card · release 2.0

## Research question and intended use

How much of strict multilingual entity detection survives changes to names, cues and formatting? This fictional Algerian financial corpus supports local detector comparison, error analysis and controlled robustness studies for AmanAI. It does not establish privacy after masking, production accuracy, document authenticity or regulatory compliance.

## Composition

| Partition | Documents | Empty | Mentions |
|---|---:|---:|---:|
| Train | 40,000 | 4,800 | 155,272 |
| Development | 5,000 | 600 | 19,322 |
| Reserved test | 5,000 | 600 | 19,493 |

Test totals come from the generation manifest. No detector read this partition. Each split contains equal numbers of French, Modern Standard Arabic, Algerian Darija, Arabizi and Arabic–French messages. The eight topics are loans, complaints, transfers, account opening, email follow-up, statements, access support and cards. Forms account for 20%, semi-structured requests 25%, templated prose 35% and conversation 20%. These shares were chosen for experiments.

## Construction and annotations

Seeded compositional sampling combines bilingual lexical families, role-specific values, request wording and message layout. The 18 types are defined in [the schema](../../schema.json). Annotations are emitted at insertion time and checked using Unicode slices, span order, repeat numbering and JSON round trips. Reference labels are synthetic and machine-created. No human validation is claimed. A [separate provisional challenge report](../../reports/v2/challenge_set_report.md) describes 500 additional messages; challenge inputs and review materials are not included in this repository.

## Access, ethics and limitations

Use the local UTF-8 JSONL files in data_v2. Context sidecars are scorer-only. Generated strings can accidentally coincide with people, addresses or reachable numbers. Never contact or transact with them. There are no source customer records. Avoid uploading the corpus to hosted inference services. No license for redistribution is inferred here.

The naming inventory uses constructed forms and uneven compound patterns. The geographic set is a historical reference list. Scripts and cue structures repeat. Administrative, informal and conversational language require native review. See [limitations](limitations.md).

## Reproduction and versioning

The manifest identifies the frozen release. The lexicons and grammar are versioned in resources/v2 and src/v2. Future revisions should get new directories and manifests. The pilot preceded the release and is excluded from scoring. See [generation](generation_methodology.md) and [evaluation](evaluation_protocol.md).
