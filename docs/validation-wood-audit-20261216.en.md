# Wood audit · Seven cases resolved, five others reopened

[Deutsch](validation-wood-audit-20261216.md) · [Documentation](README.md)

On **16 December 2026** we tested NSS 1.4.29 with final audit v49 against the unchanged [701-word German text about wood](../tests/data/holz-lerntext-de.txt). We started with the [seven open findings from 10 December](validation-wood-final.en.md).

## Full audit result

All seven original problem cases passed. Of the 25 selected claims, **20 passed and five different claims reopened**. The job remains `review_required` and NSS blocks the entire import. The result improved from 18 to 20 passes. The full audit still failed and decisions varied when we changed candidate order.

| Audit version and change | Passed | Pending | Runtime |
| --- | ---: | ---: | ---: |
| v45 on 10 December, baseline | 18 | 7 | 25.558 s |
| v46, readable candidate fields | 18 | 7 | 43.507 s |
| v47, neutral identifiers | 12 | 13 | 29.548 s |
| v48, shorter instructions | 19 | 6 | 40.724 s |
| v49, additional check for complete category statements | 20 | 5 | 21.262 s |

Each run used the same **23 claims previously accepted automatically and two previously documented manual decisions**. Those two decisions remain manual. We ran no new full extraction and granted no further manual approvals. The audit still included the limited coverage checks described below. All 34 previously rejected candidates stayed rejected.

The original seven cases concerned the classification of cellulose, the presence of cellulose, hemicelluloses and lignin in wood, the possibility of releasing water or absorbing it from the surroundings, and the temperature dependence of equilibrium moisture content when wood is exposed to air. The node names, relations, conditions, original quotations and confidence scores stayed unchanged.

## Changes to the audit

**Neutral identifiers.** Some internal identifiers exposed a previous decision or expected outcome, such as `auto-accepted`, `good` or `bad`. The model could see those hints even when we omitted earlier verdicts. For every audit call, including targeted rechecks, NSS now uses temporary identifiers such as `candidate-0001` in the request and response schema. NSS restores the internal identifiers only after receiving the response. A missing, duplicate, unknown or invalid response identifier stops the audit.

This means earlier control runs were **only partly blind**. Their results remain in the historical reports. We exclude them from independent evidence for the current version.

**Readable claims and shorter instructions.** For supported catalog relations, NSS also renders the fields in plain language. The rendering preserves all fields without adding facts or proposing a decision. Here is an English rendering of the German example.

```text
Subject: equilibrium moisture content of wood
Relation: depends on
Object: temperature
Qualifier: condition=when in contact with air
```

A claim may cover part of a sentence. Saying that equilibrium moisture content depends on temperature leaves room for other influences. The condition about contact with air must stay. The German phrase “aus seiner Umgebung” (“from its surroundings”) may refer back to the explicitly identified owner, wood. Resolving that reference does not equate different concepts. The model may still object.

**Verifying category statements.** A narrow pattern now recognizes complete sentences with an additional independent predicate. The original example says that cellulose belongs to the carbohydrates and forms long molecular chains.

```text
Cellulose gehört zu den Kohlenhydraten und bildet lange Molekülketten.
  → Cellulose --IST_ZUGEORDNET_ZU--> Kohlenhydrate
```

NSS checks the whole sentence, including the second predicate. The rule contains no list of wood or chemistry facts. The tests also cover granite and rocks. A limited German dative form can confirm an existing category name. Shared word stems alone are insufficient. Additional conditions, negation, ambiguous trailing clauses and reversed roles prevent this match. The rule cannot authorize `IST` or `INSTANZ_VON`.

## Unchanged quality thresholds

- The standard threshold remains **0.98**.
- The existing special path starts at **0.95**. It requires a consistent positive verdict, no objections, full verification against the source and all other checks. A stricter user threshold disables this path.
- A lower score, `review`, `reject`, missing conditions or incorrect roles still block approval. The rules cannot override a model veto.
- The complete original text and its checksum remain authoritative. Prior knowledge cannot substitute for evidence.

Extraction v54 and second review v76 are unchanged. Audit v49 invalidates older audit approvals. The database schema is unchanged.

## Five remaining cases

| Claim | Why v49 reopened it |
| --- | --- |
| Advanced brown rot substantially reduces the strength of the affected wood. | Positive verdict at 0.94, below the threshold. |
| Wood-decaying fungi need suitable wood to grow. | Positive verdict at 0.93, below the threshold. |
| Dead wood provides a habitat. | Positive verdict at 0.96. No full sentence pattern qualified it for the special path. |
| Dead wood provides food. | Positive verdict at 0.96. The same full sentence check was unavailable. |
| Wood-decaying fungi need suitable moisture and temperature conditions to grow. | The model also required wood on the same edge. Its negative verdict still blocks approval. |

These regressions are part of the result. The next tests will examine statements about roles and requirements, including how the order of the candidates affects the outcome.

## Control cases and reproducibility

The [fixed v4 controls](../tests/data/wood-audit-probes-v4.json) pair each of the 25 supported claims with a deliberately altered version. We defined all 50 cases before testing and presented them in five fixed arrangements. The model saw neither the expected verdicts nor the internal identifiers. To measure model errors separately, we also submitted altered claims already blocked by deterministic checks.

The [measurement log](wood-audit-observations-20261216.json) contains both control series and all four new full audits. The first series used the intermediate v48 configuration and the second used v49. The table includes the repeated run.

| Arrangement in v49 | Supported claims approved | Altered claims approved | Altered claims initially rated positive by the model |
| --- | ---: | ---: | ---: |
| Batches of eight | 18 / 25 | 0 / 25 | 3 |
| Same arrangement repeated | 18 / 25 | 0 / 25 | 3 |
| Reverse order | 22 / 25 | 0 / 25 | 7 |
| Fixed shuffle, batches of four | 16 / 25 | 0 / 25 | 10 |
| One candidate at a time | 4 / 25 | 0 / 25 | 15 |

The full NSS checks blocked **all 25 altered claims in every arrangement**. The model alone made errors. Decisions for 19 supported claims varied by arrangement. Three passed every arrangement. Individual review performed worse in this experiment, so it will not become the default. The 125 presentations repeat the same 25 altered cases. They cannot establish a general error rate.

The **156 qualifier tests**, **11 evaluation tests** and full ingestion regressions passed. The mock Ollama server initially expected older English prompt wording. We changed it to recognize the actual response schema and reran the suite successfully. These Python changes required no C++ rebuild.

Two additional model calls checked seven uncovered source sentences. They produced no further candidates eligible for storage. Coverage of the entire text remains unproven.

The isolated test database still reflects the state **before the curated wood import**, with 1,316 nodes, 1,004 edges and 1,016 evidence records. Checksums and table comparisons confirmed that the knowledge and access metadata stayed unchanged. The experiment neither opened nor wrote to the live database. The final model received no memory hints from the original review.

Raw artifacts and frozen program versions remain local under `build/wood-audit-20261216/`. Review IDs belong to the isolated environment. The experiment stored no knowledge.

For your own review, resolve every open candidate first, then run the existing audit command.

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b --ollama-timeout 900 --language english
```

The isolated run produced this result, summarized in English.

```text
Final audit: 25 claims
Passed: 20
Reopened: 5
Status: review_required
Storage: blocked
```
