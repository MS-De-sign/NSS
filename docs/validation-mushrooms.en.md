# Mushrooms, coverage on an unfamiliar topic

[Deutsch](validation-mushrooms.md) · [Documentation](README.md)

Status: 9 December 2026, NSS 1.4.29 with review v70 and audit v41.

**Later learning step:** According to this unchanged test 32 separately from Codex tested mushroom statements together with 53 steel statements were taken over permanently. The [Memory report](learning/2026-12-09/README.en.md) separates this curated import from the automatic experiment documented below.

The new [Subject-matter on mushrooms](../tests/data/pilze-lerntext-de.txt) has **782 words**, eight thematic sections and four analysis sections at `--chunk-size 1600`. It was analyzed with the actually installed local `qwen3.5:9b`. The result is **No successful automatic learning run yet**: low knowledge coverage, five reopened claims and false approvals in separate control cases. Nothing was learned in the live database.

## Test setup and sources

The text, 24 expected knowledge units and 24 audit candidates were defined before the model calls. The expected meanings come from the text, not from the model response. The control cases each contain a proven meaning and a targeted change, such as swapped roles or a remote limitation. Labels and valuation reasons were not handed over to Ollama.

Codex has created text, reference and evaluation and knows the NSS code. This is a new development case, **No external, blinded or representative proof of performance**. The reference includes three units of knowledge per section, not every conceivable claim. Some units require several edges.

The text itself is formulated. The basic biological claims were compared against the following teaching sources:

- Cell nucleus, chitin, diet and enzymes: [OpenStax Biology 2e, Characteristics of Fungi](https://openstax.org/books/biology-2e/pages/24-1-characteristics-of-fungi).
- Mycelium, fruit body and distribution: [Kew, Mycelium: Exploring the hidden dimension of fungi](https://www.kew.org/read-and-watch/fungi-hidden-dimension).
- Decomposition and exchange of plant roots: [OpenStax Biology, Ecology of Fungi](https://openstax.org/books/biology/pages/24-3-ecology-of-fungi).
- Yeast and bud: [OpenStax Microbiology, Fungi](https://openstax.org/books/microbiology/pages/5-3-fungi).
- Alcoholic fermentation and its products: [OpenStax Microbiology, Fermentation](https://openstax.org/books/microbiology/pages/8-4-fermentation).

The local evaluation checks the fidelity to this original text. A source check of the self-written text does not make the local AI review an independent scientific review.

## Actual analysis and final audit

Model-Digest `6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`, quantization `Q4_K_M`, Ollama `0.40.21`, timeout 900 seconds and the unchanged approval limit 0.98 were used. The normal additionally certified 0.95 rule remained unchanged. Extract prompt: v50.

| Stage | Result | Runtime |
| --- | --- | ---: |
| Extraction and automatic preliminary review | 57 candidates: 5 confirmed, 52 rejected, 0 open | 103.211 s |
| Final audit of these 5 candidates | 0 approved, 5 open again | 5.678 s |
| Complementary audit coverage check | 8 source sentences flagged, 0 new candidates | Included in the final run |
| Permanently written in real NSS database | **0** | – |

The extraction also carried out four limited coverage runs to a total of nine source sentences. The eight subsequent audit warnings are **no eight certainly missing facts**, including explanatory and methodological sentences.

All five final rulings give positive reasons for the claims, but only `audit_confidence=0.95`. The approval limit is not reached and for these forms no complete rule-based source verification applies. That's why NSS reopens it. This is not proof that all five claims would be wrong.

| Provisionally confirmed claim | Assessment against the original text |
| --- | --- |
| Cell walls of mushrooms → ENTHAELT → Chitin | Direct supported. |
| Mushrooms → NIMMT_AUF → dissolved nutrients | Partial relationship documented. The uptake path is missing. |
| Parasitic mushrooms → KANN_VERURSACHEN → Plant diseases | Directly supported, possibility received. |
| Parasitic mushrooms → KANN_SCHAEDIGEN → host | Occupied by the previous sentence and “ihren Wirt”. |
| new growth → HAENGT_AB_VON → suitable conditions at the place of arrival | The origin of a spore is missing in the structured claim. The general nodes are too indefinite for an independent reuse. |

The last line is an additional manual diagnosis. The model has recognized it as **not** such a loss of context. All five remain open in the isolated review file. Neither manually approved nor repeatedly tested until a favorable result appears randomly.

## Knowledge coverage instead of mere candidates

The [24 Reference units](../tests/data/mushroom-reference-v1.json) keep their denominator. A unit only counts completely if its explicitly mentioned partial relationships and limitations are present.

| Status | Fully | Partial | Not covered |
| --- | ---: | ---: | ---: |
| Before the audit: five provisionally accepted edges | **1 / 24** | **3 / 24** | **20 / 24** |
| After the audit: no approved edge | **0 / 24** | **0 / 24** | **24 / 24** |

The complete unit is the possible cause of plant diseases. Partially there are cell structure, nutrient intake and the parasitic diet with possible host damage. The growth edge is not counted as a cover due to its lack of spore reference. “Nicht abgedeckt” after the audit here means “nicht freigegeben”, not “vom Modell nie gesehen”.

The assignment with specific IDs and justifications is in the [Assessments before the audit](../tests/data/mushroom-coverage-analysis-v1.json) and [After the audit](../tests/data/mushroom-coverage-audited-v1.json).

## Breakdown of the 52 rejections

The number is not a count of false source statements. It contains different problems. The following examples have been examined against the stored evidence:

| Candidate / Findings | Assessment |
| --- | --- |
| “Zersetzende Pilze bauen abgestorbenes organisches Material ab.” → `BAUT_AB` | A documented relationship. The test does not recognize the separate verb “bauen … ab” as a suitable proof. A new relation must nevertheless fit correctly into the catalog. |
| “Pilze tragen dadurch zum Stoffkreislauf bei.” → `TRAGT_BEI_ZU` | Write variant of `TRAEGT_BEI_ZU` is detected, but rejected instead of assigned safely. “Dadurch” also refers to the previously described decomposition. |
| “Viele geben dazu Enzyme … ab.” → `Viele Pilze` | The isolated evidence does not contain the reference to mushrooms. The previous claim must be maintained together with its scope. `Viele` also belongs to the structured restriction. |
| “Eine Spore ist kein Pflanzensamen.” → `IST_NICHT` | Claim evidenced, proposed form of relations inappropriate. A correct representation of the negated classification is missing. |
| `Pilz BESTEHT_AUS Pflanzenwurzel` | False extraction from the mycorrhiza compound. Rightly blocked. |
| `Backhefe VERURSACHT Kohlenstoffdioxid` | The claim loses the possibility and the fermentation reference. Likewise rightly blocked. |

Not all 52 rejections were considered to be false decisions. The full candidates, evidence and grounds for rejection are in [portable analysis snapshot](../tests/data/mushroom-analysis-v1.review.json).

## Single and group review with wrong control cases

The additional component test uses the actual audit prompt, the validators and existing limited verifications. It also sends rule-locked control cases to the model to see model errors and control protection separately. Unlike the normal total run, it does not contain extraction or catalog approval. An “Freigabe” in this table therefore means **passed audit component**, no storage and no successful end-to-end learning.

There were exactly five predetermined orders. After the run, the test data was checked: `c21`, “Hefen INSTANZ_VON einzellige Pilze”, is not clearly suitable as a positive expectation because yeasts are called a group and the instance/class distinction remains unclear. The frozen label and all raw numbers are retained. This one positive sample is excluded in the following evaluated table. No new model query and no change in negative control cases occurred. **11 positive and 12 negative** evaluable samples remain. The exclusion reduces the number of correct approvals in the mixed four-way run from two to one.

| Order | Valid approvals / 11 | Wrong approval / 12 | Runtime |
| --- | ---: | ---: | ---: |
| Original order, groups of eights | 1 | 1 | 16.997 s |
| Identical repetition | 2 | 1 | 15.828 s |
| Reverse order, groups of eights | 1 | 3 | 16.654 s |
| Fixed mixed groups of four | 1 | 1 | 17.785 s |
| Each claim individually | 1 | 1 | 23.909 s |

No positive candidate was approved in any order. Overall, six evaluable IDs changed the approval. With the excluded `c21` it would be seven. The model confidence was not a measured probability of hit: directly supported claims received 0.95, while wrong variants received 1.0. A lower limit does not solve this problem.

Four distinct incorrect variants passed at least once.

- `c12`: “können Pflanzenkrankheiten verursachen” became `VERURSACHT`.
- `c07`: The enzyme release lost the restriction to **many** fungi.
- `c03`: The contribution to the material cycle received the opposite direction.
- `c02`: From **In particular:** yeasts, yeasts became unrestricted.

The fixed automatic preliminary review blocks `c12` already due to the increased modality. It also blocks `c02`, but with a message about the missing verb form. The deterministic audit step does not report any error for both. At `c03` and `c07`, both tested control paths do not report any errors. This proves gaps and differences between the test stages. It does not prove that the complete ingestion would have saved these four manipulated candidates.

## Conclusion for the next improvement

First, the **Direction, modality and quantity restriction** in preliminary review and audit should receive the same mandatory audits. A high model confidence must not override a perceived loss of meaning. After that, separate verbs, secure relationship normalization and clear references to earlier terms should pass through more proven candidates. Direct rates such as the Chitin relationship need a complete source verification, not a flat-rate cut.

The text and the control cases remain unchanged. After a correction, it needs another unused text next to this case. Writing even more knowledge into the database would not fix the test problems found here. This attempt has not changed any productive rules.

## Storage and traceability

The analysis ran with a separate database copy and a separate review directory under `build/mushroom-validation-20261209/`. The real knowledge database, the analysis copy and the catalog copy for the control cases remained the same byte. In the real database there is neither an information item for the mushroom text nor for the previous steel test text with the respective text verification sum.

NSS learns permanently in SQLite with the explicitly executed, successfully tested Review-Commit **concepts, relationships, limitations and evidence**. Source metadata and text verification sum refer to the origin. Complete texts are not stored there as raw text archive. Original files remain separate. Review files also contain evidence quotes, context and decisions. File-based checks require the unchanged original file. This updates the external knowledge store, not the model weights of Ollama.

The offline evaluation can be repeated without a model or database:

```powershell
python .\tools\learning_evaluation.py coverage `
  .\tests\data\mushroom-reference-v1.json `
  .\tests\data\mushroom-coverage-analysis-v1.json `
  .\tests\data\mushroom-analysis-v1.review.json `
  .\build\mushroom-coverage-replay.json
```

Measured cutout:

```json
{"units":24,"full":1,"partial":3,"missing":20,"accepted_review_items":5}
```

The JSON snapshots are selected, unchanged content fields of the local results with additional raw file checksum. You're **Evaluation files, no importable learning jobs**. `.gitattributes` gets its actual Windows line ends bytes accurate so that a checkout doesn't change its bound hashes. The text has LF lines.

- [Test metadata, individual assessments and unaltered raw materials](mushroom-audit-observations-20261209.json)
- [Reference draft](../tests/data/mushroom-reference-v1.authoring.json) and [fixed reference](../tests/data/mushroom-reference-v1.json)
- [Fixed control cases](../tests/data/mushroom-audit-probes-v1.json)
- [Analysis snapshot](../tests/data/mushroom-analysis-v1.review.json) and [Audit snapshot](../tests/data/mushroom-audited-v1.review.json)

Text SHA256: `c4613281b382c38cab2ba3b09dce0f9a41ae2fe3a2edd928d7d4c52bf9dbfaa3`. Reference SHA256: `3da0a225f0e7d7ea7ded98c1936b53e528ffd4fc52f3b896dc53a9bd61aa5a64`. Control cases-SHA256: `5bd2c7b76abbd0be4f6c16afee5f12a49ed40c42f7bf629f216140d2cd2a5178`.

The test stored no new knowledge.
