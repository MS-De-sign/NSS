# NSS 1.4 · Compare claims with stored knowledge

[Deutsch](architecture-1.4.md) · [Documentation](README.md)

NSS 1.4 compares new claims with existing knowledge. During the second review the model sees a small part of the graph to help it recognize existing concepts. The original source must still support every claim.

## Procedure

```text
Source text
   │
   ├─ 1. Independent extraction by Ollama
   │      no access to existing NSS knowledge
   │
   ├─ 2. Deterministic checks
   │      evidence, direction, modality, terms and relation
   │
   ├─ 3. Read-only memory comparison
   │      exact nodes or aliases, same edge, selected neighboring edges
   │
   ├─ 4. Second Ollama review
   │      check the source separately from the memory comparison
   │
   ├─ 5. Review file
          clearly new, corroborating or related → can be accepted automatically
          conflict, alias or ambiguity          → manual review
   │
   └─ 6. Independent final audit
          fixed quality rules + local check against the exact quotation
```

This order prevents confirmation errors. If the first AI were to see the existing network before extraction, it could subconsciously press new claims into known patterns or skip unexpected information.

In the final audit `evidence_quote` is the basis for proof. The broader `source_context` may only resolve a reference explicitly used in the evidence. Qualifications, conditions or claims from adjacent sentences are not transferred to the triple.

Before the second review, NSS can supplement narrowly defined, fully documented claims with limitations from source text when the first extraction leaves them out. For example, at a given temperature, an explicitly mentioned maximum density is represented as a property with condition. In the case of a reference to two directly adjacent sentences, `evidence_quote` contains both original sentences. The supplement bears `extraction_method=literal_qualified_source`. It passes through the same barriers, the second model test and the final audit as other candidates. A faulty model proposal remains visible separately. Details and counterexamples: [Claim qualifiers](qualified-claims.en.md#proportions-scope-of-effects-and-temperature-conditions).

In case of limited active sentences of changes, an additional lock controls which explicitly named causers have the verb. A concept from a follow-up sentence cannot take over this role. Lost “kann/können” also prevents the approval of a claimed change. This test also applies in the final audit and is not a new acceptance rule. For example, see [Who changes what?](qualified-claims.en.md#who-changes-what).

In addition, an alternative material stock is not disassembled into several unrestricted components. Influencing relationships retain their property as a reference. The owner does not replace the property. A closely documented adjacent plural reference can be added as a complete property name. Details and limits: [Material alternatives and influenced properties](qualified-claims.en.md#alternative-materials-and-affected-properties).

## A bounded view of stored knowledge

For a pre-validated candidate NSS reads the SQLite database only in read-only mode. The internal object shall bear the identifier `nss-memory-context/2` and shall contain at most:

- three exact hits per subject and object via canonical names or curated alias,
- three exact identically directed edges of the same relation,
- eight strongest adjacent edges of found nodes,
- The number of supporting and conflicting independent sources.
- Identification of whether the same Independence Group has already provided evidence.

Raw texts and complete evidence documents are not loaded from the database. If no database exists or the memory check is disabled, the normal independent auto check remains functional.

For the name resolution, the matching uses the same rules as the Core: ASCII capital letters and `ÄÖÜẞ` are downgraded. ASCII empty space is unified. `SÜẞWASSER` thus finds the existing nodes `Süßwasser`. `Maße` and `Masse` remain different, as do full-width characters and their ASCII correspondences. A further Unicode folding does not create an implicit alias here.

## Classifications

| Value | Meaning | Automatic approval possible? |
| --- | --- | ---: |
| `new` | The directed claim is not yet available. | yes |
| `supports_existing` | The source supports an existing claim. | yes |
| `contradicts_existing` | The source contradicts existing knowledge. | no |
| `related_existing` | Known nodes or neighboring edges help in classification. | yes |
| `possible_alias` | A name could denote an existing node. | no |
| `unclear` | The comparison is not certain to decide. | no |
| `unavailable` | Database missing or not fully read. Novelty unknown. | Source check continues. No confirmation from the memory |
| `disabled` | Memory check has been explicitly disabled. | Source check continues |

A failed match is never output as `new`, even if the model suggests this. The source can still be independently checked. The memory reference remains unknown. At `--no-memory-context`, `disabled` is reported instead. Summaries and the interactive display also recognize in older review files `available=false` and show no invented novelty proof. This does not rewrite saved decisions.

For older Windows imports NSS relation names first reads as bytes and decoded valid UTF-8 sections unchanged. Only single invalid bytes for `ÄÖÜäöüß` may be read after the previous Windows character format. This is done exclusively when reading `edges.relation`. Nodes, evidence and other fields do not receive a flat-rate replacement decoding. Other damaged signs continue to lead to `unavailable` instead of passing an edge silently. `encoding_warnings` mentions the affected edges. Neither their stored bytes nor IDs, meanings, weights or evidence change. The decoding also does not create a relationship aliase and does not extend an exact edge comparison.

A possible automatic approval also presupposes that the second AI confirms the claim solely on the basis of the original text with at least the configured limit value and that all deterministic rules are re-established. The memory classification can never replace this source check.

Even after a manual or automatic approval, the commit remains blocked until `review audit` has independently checked all the claims that are still accepted against their source excerpt. The existing memory is also not used as evidence in this last step. Only flagged claims are reopened. A later change invalidates the previous audit approval. Relationous source sentences without previous candidates are specifically extracted again and supplemented as open `coverage_gap` points at most. Even existing neighbour knowledge may not automatically confirm these cover candidates.

## Example

Existing knowledge:

```text
Feuer   --ERZEUGT--> Wärme
Heizung --FUEHRT_ZU--> Wärme
```

New source:

```text
Eine Heizung erzeugt Wärme.
```

NSS finds the known nodes `Heizung` and `Wärme`, but no existing `ERZEUGT`-edge between them. The candidate is therefore `new`. The existing `FUEHRT_ZU`-edge appears only as neighboring knowledge. Neither `Heizung = Feuer` nor an additional edge is derived from this.

If an independent source returns `Feuer --ERZEUGT--> Wärme` again, the classification is `supports_existing`. The core of the existing edge adds further evidence to the later confirmed learning completion. Several documents of the same `independence_key` group do not count as several independent sources.

## Conflicts and identity safeguards

A new negative evidence for the same directed claim is presented manually as `contradicts_existing`. NSS does not overwrite either the existing source or the edge. After approval, support and opposition remain separately explainable.

A similar name or neighbor proves no identity. The second examiner may report `possible_alias`, but shall not produce aliases, node merge or edge. The curated commands `node alias add` and `node merge` with preview remain responsible for this.

## Operation

The normal 1.4 call automatically activates the memory check:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Example output

```text
Chunk 1/12: memory comparison (2 exact matches, 3 with related knowledge)
Local automatic review: 5 accepted, 1 rejected, 2 pending
Memory comparison: 2 new, 2 support existing knowledge, 2 linked to prior knowledge,
                     1 contradicts prior knowledge, 1 possible alias
```

For an A/B test, only this step can be deactivated:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --auto-review --review --no-memory-context
```

The switch does not alter the first extraction or the database. Because it is part of the Analyzer ID, intermediate states of both variants are not mixed.

## Hardening in 1.4.1

NSS 1.4.1 can re-evaluate an existing review file with the current rules. The stored evidence and context sections are used. The first Ollama extraction is not repeated. The new order refers over `parent_job_id` to the unchanged original and documents `extraction_requests: 0`.

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

A complete review is only possible as long as no manual decisions have been saved in the initial job. Since 1.4.29, `--pending-only` has received existing decisions and only checks open candidates in a new list. This also allows a follow-up after manual processing. An identical re-review call is idempotent and uses its already created review file.

Clear measurement conditions, approvals and directly named property owners are supplemented from the evidence before the model test. The binding is again determined from the sentence at validation. The change protocol `source_repairs` is not proof and not approval. For example, at `Sensor --ERREICHT--> höchste Genauigkeit bei 25 °C` the sensor remains as a common node. Details and Command Outputs: [Release 1.4.29](release-1.4.29.en.md).

The relation `KANN_DIENEN_ALS` explicitly preserves possible uses. If a source sentence like “Aktivkohle kann als Filter eingesetzt werden” is missing completely in the extraction, a narrow literal pattern complements the candidate before the second review. It passes through the same evidence, concept, relations, model and audit exams. `extraction_method: literal_modal_usage` documents only its origin. “Das Material kann als Filter eingesetzt werden” is a visible candidate, but without a clear designation of the material no automatic approval.

For `BESITZT`, `REGULIERT` and quantitative `ENTSPRICHT` claims a complete subject-predicate object binding must be available in the evidence. Properties retain their expressly mentioned adjectives, quantities their approvals and units. These narrow patterns use the existing `0.95` threshold for literal claims after positive model decision and all other tests. The general threshold remains `0.98`. Deviating stored modality, direction or other meaningful relationship meta data prevent this automatic approval.

At “X entsteht durch Y”, the causal direction is `Y --VERURSACHT--> X`. If the model is nevertheless rejected with a reversed direction, it will once receive a consistency demand. A further negative assessment is not overruled.

Further rules resolve omissions. In “Werte über 7”, only a single scale named immediately beforehand (`pH-Wert`) can produce `pH-Werte über 7`. Both consecutive sentences form the evidence. Multiple scales, paragraph breaks or more distant mentions prevent this resolution. In “den Druck beziehungsweise die Energie des Wassers” both simple property nouns share the same reference. An own owner of the first nouns will not be replaced. Each change remains visible under `source_repairs`.

The final audit evaluates the faithfulness of the claim, not the probability of its actual occurrence. The value output by the model is not empirically calibrated. In general, the model threshold continues to apply `0.98`. In addition, a positive, uncontroversial judgement from `0.95` onwards can be approved by a complete sentence pattern proof: closely recognized passive role lists, concrete properties, directly adjacent property causes and fully documented `qualifiers`. Also, a complete simple penetration set (`X dringt in Y ein`) can obtain this proof. A closely recognized subsequent action with its own modality and condition must not alter the first claim: At “Wasser dringt in Spalten ein und kann beim Gefrieren das Gestein sprengen”, blasting remains possible, while only the penetration claim receives this proof. Conditions or negations at the intrusion as well as ambiguous sentence connections do not meet it. Subject, relation, object, limitations and catalog semantics must match. The test uses the original evidence, no stored repair claims. An explicitly higher threshold than `0.98` disables this path.

`BEWEGT` is a directed physical movement. The automatic path requires named objects and a directly bound active sentence. Coordinated moving subjects may have the same expressly mentioned subject. “Wind, Wellen und Gletscher bewegen Material” is technically rejected because of the indeterminate objective. The source is not considered wrong. Only no isolated memory statement is stored from it. “Wind bewegt Sand” can be tested if exactly this claim is in the text. However, the new relation remains open even at a high model value to the human semantic test: In the control test emotional “bewegen” was mistakenly accepted as physical. It does not receive an audit exception at low confidence and no unattended learning approval. The rest of the relations retain their previous rules.

`quality_audit.acceptance_basis=literal_witness` marks this separate rule. `literal_witness` contains rule, evidence, limit values and unchanged model verdict.

Audit v20 also deals with two limited contradictions between the model foundation and the candidate structure: an alleged exchange of subject and object or an allegedly in the node name set, which actually lies separately in `qualifiers`. The claim that the quantity is missing can also be examined in this way if exactly the quantity field concerned and its full evidence are available. One independent recheck is possible only when the full sentence pattern supports every field of the unchanged claim and all normal safeguards pass. Matching error codes and a corresponding justification are additionally required. Further objections, such as a missing condition, preclude this path.

The review receives the complete proof and the candidate as a compact, purely mechanical view `source_node_name -> edge -> target_node_name`. `edge.qualifiers` shows the claim qualifiers separately. The previous judgment and larger neighboring sections are not sent along. A new judgment must again comply with the normal clearance rules. Renewed rejection, uncertainty, faulty output or connection errors remain open. There will be no further semantic review for the same candidates within this audit. Both judgments and the view are in `quality_audit.structure_recheck`. `structure_recheck_count` counts the attempts. A higher model value or a positive judgment is not specified. All passed model tests retain `model_decision`. A high value does not overwrite contradictory reasoning. The review of the eight water points does not show any general accuracy for other texts.

Without such approval, at `pass` without error codes, a value from `0.95` below the set threshold and fully proven literal binding is exactly an independent inspection possible. It applies to explicitly possible roles as well as the described scales and owner's evidence records. The rule calculates its binding again from the evidence. Repair metadata are not proof. The second judgment must meet the same audit threshold. `review`, `reject`, error codes and still too low values continue to lead to an open point. A damaged response leaves the audit incomplete without changing decisions. `quality_audit.literal_recheck` records both responses. `literal_recheck_count` counts the checks. This is an additional reading of the same model, not a statistically independent confirmation by another model.

An incomplete structured result of the local second review is repeated up to twice with increasing output limits. If the third attempt remains incomplete, the candidate will not be rejected or automatically learned, but marked as manually open. Other candidates and sections continue.

The memory classification is now completely limited by the read snapshot:

- `supports_existing` and `contradicts_existing` require a documented exact edge or a opposite direction declared via the relation catalog.
- existing neighbouring edges may not exceed `related_existing`.
- without known nodes, classification `new` remains.
- a different model proposal is recorded but not accepted.

In addition, identical triples per source are merged. Secure language relations such as `IST_TEIL_VON` → `TEIL_VON` and `UMFASST` → `ENTHAELT` are normalized before the second review. Incomplete brackets, aborted number phrases, sentence fragments and coordinated objects without a common reference word remain technically blocked.

## Review remaining items by group in 1.4.2

Open unknown relations are now grouped according to their proposed name. A group decision can assign all still open occurrences atomically to an existing relation, reject it jointly or approve the new relation once. NSS checks each claim concerned prior to assignment. If a claim fails, the whole group remains unchanged. No partial decision is made.

Also an unknown projected relation is now going through the local second review. Your assessment is stored as a clue, but may not trigger an automatic decision. Every deterministically valid proposal remains open until its relationship has been consciously assigned, rejected or included in the controlled catalogue. The language model never independently expands the relation catalog and must not discard new meaning on its own.

The general limit for automatic approvals remains at `0.98`. A narrowly defined exception applies from `0.95` exclusively to explicit structural listings with at least two candidates of the same source, subject, relation and evidence excerpt. Only `BESTEHT_AUS` and `ENTHAELT` are permitted. Context claims, incomplete evidence or linguistically incorrect concepts are excluded. The review identifies the exception with `threshold_override: explicit_structural_enumeration`.

In addition, ownership and component roles are tested at `ENTHAELT` and `BESTEHT_AUS`. `Der Index des GISS und der NASA enthält Daten`, for example, must not be `NASA --ENTHAELT--> Daten`. The grammatical subject is the index. Likewise, the proposed object must depend on the same relationship predicate. `Die Definition umfasst A und nimmt B in den Blick` must therefore not be used to produce `Definition --ENTHAELT--> B`.

Further deterministic barriers detect separated prepositional and posesive fragments, incomplete relative time data as well as single dating time data. The safe `BEEINFLUSST_VON` relation variant is normalized before the `WIRD_BEEINFLUSST_VON` test.

The review prompt version is `nss-ollama-review-de-v11`. As a result, an 1.4.2 review of an older review file creates a new, comprehensible result. The first extraction remains unchanged at `nss-ollama-de-v8`.

## Decisions grounded in the source in 1.4.3

The human review is not a general knowledge test. Without specialist knowledge, a user cannot reliably decide whether a claim about climatology, medicine or mechanical engineering is objectively true. NSS therefore separates three questions:

1. The analyzer proposes a directed tripel.
2. The technical and local AI test asks whether the visible source section of this tripel actually expresses.
3. Source reliability and further independent evidence later determine how strongly the claim is weighted NSS.

A review-approval therefore only means: “Diese Quelle stützt dieses Tripel.” It does not mean: “Diese Behauptung ist endgültig wahr.” If even the source fidelity is not recognizable without expert knowledge, the menu offers a safe decision “unklar – nicht lernen”. Thus, ignorance is not replaced by instalments.

In relation assignments, source fidelity alone is not sufficient. The old surface showed lexical-like relation names as “passend” and chose the first as standard. As a result, about `KOOPERIERT_MIT` could be mistakenly mapped to `KORRELIERT_MIT`. 1.4.3 treats such hits only as untested writing similarity, does not set a default value and shows before a confirmation:

- human legible description.
- positive or negative polarity.
- Basic relationship and modality,
- directional or symmetrical meaning.

For new negative relations an existing positive basis is mandatory. For example, the Triple `A --BEEINFLUSST_NICHT--> B` uses the base `BEEINFLUSST` with `polarity=negative`. A positive polarity does not mean “gut”, but only that the relation is declared and not denied.

## Atomic rollback of a review

A completed review stores source, information item, nodes, edits and evidence in a learning report. `review rollback` uses its counter as a security condition. In the preview, the core executes the complete rollback in a transaction and discards it. A commit is only possible if the match is accurate.

Before the commit, the orchestrator automatically creates an SQLite backup. After that, the core removes the evidence of the information object, deletes only learning edges not otherwise documented, recalculates older edges from remaining evidence and removes only the thereby orphaned new nodes. Unused relations approved in this review can also be removed. Any deviation stops the entire transaction.

## More stable learning preparation in 1.4.4

The relation catalog must meet two conflicting requirements: it should receive different meanings, but it must not store every time form and every sentence as a new relation. 1.4.4 therefore supplements few technical predicates that can be used across domains and provides frequent grammatical variants on them. For example, both `ENTWICKELTE` and `ENTWICKELTEN` are tested as `ENTWICKELT`. A passive form, on the other hand, is canonized only as `WIRD_ENTWICKELT_VON` if its opposite direction is maintained. This normalization does not change either subject or object.

The second examiner remains an uncertain language model. Its adoption is therefore examined by another deterministic barrier before unattended learning. Only built-in relations with a specific proof rule may happen automatically. A custom relation created at runtime remains manual regardless of the model security. This means that an earlier human catalog error cannot be massively amplified by later model runs.

The evidence check also looks at grammatical embedding. `enthält Einheiten für neuronale Netze` does not follow `ENTHAELT → neuronale Netze`. The object of the contain relation is the units. Restricted negation as well as `nicht jeder Computer besitzt einen Bildschirm` must not appear as universal `BESITZT_NICHT`.

For locally unique pronoun evidence records, the exact evidence may include up to two immediately previous sentences. As a result, the named antecedent and the pronominal claim are jointly in the review. If the subject is not anchored in the coherent section, the candidate remains blocked.

The sectional counters remain diagnostic values. The final statistics relevant to the user are only calculated from the deduplicated review file. An unknown proposed relation confirmed by the model counts logically as open and not as automatically assumed.

## Verification against the original text in 1.4.5

A re-review of a file may not only trust the text sections of an older review file. These excerpts can come from an earlier model response and include artificial omission points, for example. NSS therefore reloads the original file path and compares the complete content with the SHA-256 hash saved at the first run.

```text
Review file
   │
   ├── Original file available?
   ├── SHA-256 unchanged?
   ├── Quotation found in the original?
   └── Does the evidence support the directed triple?
```

If the file is missing or it has changed, the re-review will be terminated. The user must then start a new analysis. This means that old candidates cannot be accidentally connected to another file.

Older candidates may include abbreviated supporting evidence such as:

```text
Mainframes ... wurden für ... Banken ... eingesetzt
```

NSS searches in the verified original file for a sentence that contains subject, object and relationship signal together. Only a clear find can replace the shortened evidence. Ambiguity or inaccessible evidence remain blocked. Automatic assumptions generally do not accept omission points.

In addition, context-dependent nodes such as `dieses Prinzip`, `solche Systeme` or `beide Ansätze` remain open until their actual reference is in the node names. A possibility is also not reinforced: `Ein Sensor kann Messwerte erfassen` is not the same as the unconditional claim `Sensor --ERFASST--> Messwerte`.

When disassembly of lists, 1.4.5 takes into account fixed constructions. `Übertragung zwischen Servern und Clients` therefore does not give rise to false individual statements `ERMOEGLICHT Server` or `ERMOEGLICHT Client`.

## Direction of naming relations in 1.4.6

The relation `WIRD_BEZEICHNET_ALS` is directed. In the formulation `X wird als Y bezeichnet`, `X` is the concept described and `Y` is its name. Both sides must not be exchanged.

```text
Diese Systeme werden als Supercomputer bezeichnet.

Systeme --WIRD_BEZEICHNET_ALS--> Supercomputer
```

The local second review can misalign these grammatical roles. NSS therefore additionally determines the range between `als` and the associated designation verb. If there is only the proposed subject instead of the object, the candidate is rejected as vice versa. If the name page cannot be recognized safely, no automatic acceptance is also made.

The test runs in two places: when the first extraction is technically shielded and again immediately before an automatic acceptance. Correct variants remain supported:

```text
Teilchips werden als Chiplets bezeichnet.
Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.
Man bezeichnet Oxidationsprozesse als Feuer.
```

## Roles, purposes and grammatical reach in 1.4.7

NSS 1.4.7 expands the German language coverage without giving the decision to the language model. A deterministic review distinguishes two frequently confused meanings:

```text
X wird als Y verwendet.                 X --DIENT_ALS--> Y
X wird für/zur/bei der Y verwendet.     X --WIRD_VERWENDET_FUER--> Y
```

In one sentence, both meanings can occur simultaneously. `Grassilage wird als Substrat bei der Produktion von Biogas eingesetzt` therefore carries both the role `Substrat` and the purpose `Produktion von Biogas`. The relation name does not contain the specific object class.

Modal words are also evaluated locally. In `Gras wird zur Dachabdeckung verwendet, die auch als Dachbegrünung erfolgen kann`, `kann` belongs to the later `erfolgen`. The already claimed use of the roof remains unmodal. In `Gras kann als Tierfutter verwendet werden`, however, the modal word belongs directly to use. This claim must not be automatically accepted as an unconditionally alleged fact.

A role test requires passive use formulations that the proposed subject is actually on the grammatical subject side of the usage verb. Thus, the ancillary sentence term `Dachbegrünung` cannot be adopted as an alleged subject of roof cover.

Further extensions cover separate verbs (`trat ... auf`) and belongings (`gehört zu`). The variants `GEHOERT_ZU` and `GEHOEREN_ZU` are canonized to the existing relation `IST_ZUGEORDNET_ZU`. As belonging can mean taxonomy, membership or loose classification depending on the sentence, it remains without its own safe rule in the manual review.

The short grass test with 51 candidates serves as a fixed regression: Under the rules of 1.4.6, only one known claim passed the technical preliminary review. A purely deterministic reshuffle of the same candidate with 1.4.7 recognizes 16 known claims, five proposed relations and 30 rejected candidates. Four of the 16 claims with `IST_ZUGEORDNET_ZU` remain deliberately manual. This evaluation is not a new Ollama run and has not changed the knowledge database.

## Membership and roles in sentences with a linking verb in 1.4.8

NSS 1.4.8 does not automatically let each relation pass through `IST_ZUGEORDNET_ZU`. Only the literal pattern `X gehört zu Y` has an automatic exception. The subject must be precisely anchored in the grammatical subject area and the object behind `zu`, `zur` or `zum`. This, for example, does not equate `Gras` with the botanically more precise plural `Gräser`.

```text
Botanisch gehören Gräser zur Ordnung der Süßgrasartigen.

Gräser --IST_ZUGEORDNET_ZU--> Gruppe der Pflanzen    zulässig
Gras   --IST_ZUGEORDNET_ZU--> Ordnung der Süßgrasartigen    blocked
```

If there is a group list after the belonging sentence, its contents must not become the object of the previous verb. Universal class and family statements, on the other hand, are more precisely canonized:

```text
Alle Getreide sind Süßgräser.
Getreide --UNTERART_VON--> Süßgräser

Süßgräser sind eine Familie von einkeimblättrigen Pflanzen.
Süßgräser --UNTERART_VON--> einkeimblättrige Pflanzen
```

Names without `als` also retain their direction: `Sauergräser werden Gräser genannt` becomes `Sauergräser --WIRD_BEZEICHNET_ALS--> Gräser`.

A second extension recognizes function roles from copula sentences as well as from leading roles. `Gras ist Lebensgrundlage vieler Tiere` and `Als Grundnahrungsmittel sind Getreidekörner ...` use `DIENT_ALS`. Constructed objects that do not stand coherently in the corresponding sentence range remain blocked.

The word form `genutzt` is now completely one of the usage patterns. If the corresponding predicate is below `kann`, the claimed claim is already technically rejected. NSS does not currently have a relation `KANN_DIENEN_ALS`. Hence the omission is safer than an reinforcement to the unconditional role.

In the retrospective deterministic test of the 38 real candidates from the 1.4.7 grass race, 15 remain eligible claims and 23 blocked candidates by the built-in rules. No candidate remains manually open alone due to a lack of relationship allocation. This is not a new model assessment and no database change. A new full run is still required for practical comparison.

## Narrower evidence scope and fewer duplicates in 1.4.9

The technical shield now takes into account three other types of apparently plausible but false links.

First of all, in the case of a prior designation with a colon, the sentence directly described remains decisive:

```text
Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:
Riedgräser ...

Riedgräser --WIRD_BEZEICHNET_ALS--> Sauergräser    blocked
```

The list entry is a member of the announced list, but not automatically an alternative name. The existing correct form `Als Feuer bezeichnet man Oxidationsprozesse` remains permissible because `Oxidationsprozesse` is described there directly by the designation verb.

Secondly, a reflexive predicate does not have a freely complementary relationship goal. NSS rejects any model suggestion of `Erosionsverhalten --AENDERT_SICH_STARK--> Gräser` based on `Das Erosionsverhalten änderte sich`. Only an expressly formulated cause, effect or temporal consequence may be stored as a directed relation.

Third, NSS adjusted purely grammatical indeterminate articles in candidate names:

```text
eine geschlossene Pflanzendecke auf dem Boden
→ geschlossene Pflanzendecke auf dem Boden
```

The rule is deliberately narrow and only applies in the case of a small article and a recognizable multi-part nominal phrase. It does not replace semantic aliases or identity decisions.

If the same model from exactly the same example provides a literal object and additionally a reconstructed description with the same long content trunk, the literal form remains. A sentence with explicit coordination such as `Feuer erzeugt Wärme und Licht` is excluded from this barrier. Both objects remain their own claims.

The real 1.4.8 grass run with 38 candidates was re-shielded reading:

```text
13 claims eligible for automatic review
25 candidates blocked by rules
0 pending relation proposals
```

Neither the old review file nor the knowledge database were changed.

## Grammatical roles and lossless meaning in 1.4.10

NSS separates more clearly from 1.4.10 between a word hit and a documented directed claim. For automatic acceptance all content words of a term must occur literally or only normally bent in the evidence. For example, the old word stem comparison could incorrectly accept `Hartlaubwälder` on the strength of the word `Hartlaubvegetation`. This case remains open or is blocked instead of being automatically learned.

The owner of a relationship word is also checked more closely:

```text
Der Ausdruck umfasst Wälder und Windschutzpflanzungen.
Wald --ENTHAELT--> Windschutzpflanzungen              blocked

Leistungen der Forstwirtschaft ermöglichen Waldwege.
Forstwirtschaft --ERMOEGLICHT--> Waldwege             blocked
```

In the first movement `Der Ausdruck` is the subject of `umfasst`. In the second, `Forstwirtschaft` is only part of a possession phrase. The technically more convenient, but grammatically incorrect abstracts do not get to the automatic adoption. The same principle applies to the patient side of passive designations and relative assignments such as `Zonen, denen Waldtypen zugeordnet werden`.

Limitations are not removed quietly. A claim `Lateritboden --SPEICHERT--> Nährstoffe` would be too strong for proof `speichert kaum Nährstoffe` because the current scheme `kaum` cannot express. Such candidates are held back. This also applies to `nur wenige` and `nicht ausschließlich`. In the case of structural relationships, it also applies to typical data such as `oft` or `in der Regel`.

The modality check works per predicate:

```text
Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen.

schwere Maschinen --VERURSACHT--> Bodenverdichtungen
```

The later `können` does not belong to `verursachen`. Conversely, a real modally formulated cause remains of course `KANN_VERURSACHEN`.

Several common model formulations are mapped to existing meanings instead of creating unnecessary custom relations:

| Model form | Canonical NSS relation |
| --- | --- |
| `HEISST` | `WIRD_BEZEICHNET_ALS` |
| `WACHST_IN`, `WAECHST_IN`, `GEDEIHT_IN`, `FINDET_STATT_IN` | `TRITT_AUF_IN` |
| `WIRD_DOMINIERT_VON` | `WIRD_GEPRAEGT_VON` |
| `UEBT_EINFLUSS_AUF`, `HAT_AUSWIRKUNG_AUF` | `BEEINFLUSST` |
| `WIRD_BEEINFLUSST_DURCH` | `WIRD_BEEINFLUSST_VON` |

The assignment alone is not enough: the corresponding wording and its direction will be examined afterwards. Auxiliary verb relations such as `SIND`, related properties such as `IST_VAGE`, unknown `MUSS_*`-/`KANN_*` forms and faulty passive forms such as `WIRD_ABBAUEN_VON` are eliminated early.

An exception to the purely literal spelling is certainly reconstructable German word coordination:

```text
Mimosen- und Caesalpinaceen-Arten
→ Mimosen-Arten
→ Caesalpinaceen-Arten
```

Only the expressly following common part of the word may be added. The older protection against unsafe reconstructions like `Prozessor- beziehungsweise Rechenkerne` remains.

For regression, the existing forest review file with 1000 candidates was screened under the new rules. Because of the atomic division, the result contains 1012 individual results:

```text
34 claims eligible for automatic approval
4 claims without automatic approval
89 pending relation proposals
885 candidates blocked by rules
```

The old review file and the knowledge database were not changed. These figures describe the deterministic 1.4.10 shielding of existing candidates, no new Ollama run and no import.

## Evidence for relation choices in 1.4.11

Existing knowledge helps in classification, but must not replace the extraction content. For this reason NSS treats the relation catalog from 1.4.11 explicitly only as a vocabulary. An already known relation name also needs its own predicate in the current evidence:

```text
Wälder dominieren dort, wo Bäume gegenüber Gräsern konkurrenzstärker sind.

Wälder --DARF_NICHT_GELOESCHT_WERDEN_MIT--> Bäume   blocked
```

The extinguishing relationship comes from a different field of knowledge and has no linguistic evidence in this sentence. The fact that it is available in the NSS catalogue is not enough. This also applies to custom relations approved for the duration: At least one bearing predicate word of the relationship name must appear in the evidence. The human relations examination remains necessary afterwards.

For `FUEHRT_ZU` and `KANN_FUEHREN_ZU`, the grammatical roles are also examined with German verb clip and pre-printed sequence:

```text
Zu ökologischen Problemen bei intensiver Waldbewirtschaftung können
Bodenverdichtungen durch Forstmaschinen führen.

Bodenverdichtungen durch Forstmaschinen
  --KANN_FUEHREN_ZU--> ökologische Probleme          zulässig

Intensivierung der Waldbewirtschaftung
  --KANN_FUEHREN_ZU--> Bodenverdichtungen             blocked
```

`WIRD_GEPRAEGT_VON` also binds to the actual grammatical patients. From `das durch Entwaldung geprägte Erscheinungsbild der Länder` the appearance is linked, not the previously mentioned bush landscape and not the genitive owner `Länder`.

Short substitutes such as `Ausdruck`, `Form`, `Definition`, `Entwicklung` or `Vorgang` are not reusable knowledge nodes without their reference and are technically restrained in the Ollama pipeline. Significant names such as `Definition von Wald`, however, remain admissible.

Coordinated organizational names are no longer disassembled like normal lists:

```text
Eidgenössische Forschungsanstalt für Wald, Schnee und Landschaft
```

The full name remains a node. `Schnee` and `Landschaft` therefore cannot become own actors of `BESCHAEFTIGT_SICH_MIT`.

The real 1.4.10-forest test run with 1019 saved candidates was then shielded purely deterministically under 1.4.11 again. The atomic division resulted in 1027 individual results, of which a duplicate was merged:

```text
32 claims eligible for rule checks
1 claim without automatic approval
43 pending relation proposals
950 candidates blocked by rules
```

Previously, 109 projected relations were open in the same review file. The wrong extinguishing relationship, the swapped effect, the two false deforestation subjects and the separated components of the research institute name remain in no open or open number of candidates. The review file, the original text and the knowledge database were not changed during this regression.

## Reusable relations and active direction in 1.4.12

A knowledge graph remains easily searchable only if similar claims use the same relation names and direction. NSS 1.4.12 therefore normalises additional general predicates instead of saving the wording of each sentence as a new relation:

| Formulation in text or model | Saved Meaning |
| --- | --- |
| `X schädigt Y` | `X --SCHAEDIGT--> Y` |
| `X kann Y fördern` | `X --KANN_FOERDERN--> Y` |
| `X kann Y erschweren` | `X --KANN_ERSCHWEREN--> Y` |
| `X kann Y verdrängen` | `X --KANN_VERDRAENGEN--> Y` |
| `X bindet Y` | `X --BINDET--> Y` |
| `X grenzt an Y` | `X --GRENZT_AN--> Y` |
| `X wird mit Y erstellt` | `X --WIRD_ERSTELLT_MIT--> Y` |

Passive forms are not stored as a second meaning next to their active form. NSS replaces the endpoints before the normal evidence check:

```text
Entnahme wird vom Menschen verursacht.
Mensch --VERURSACHT--> Entnahme

Kalium wird durch Tierkot zugeführt.
Tierkot --GIBT_AB--> Kalium

Monsunwälder werden durch Regengüsse bewässert.
Regengüsse --BEWAESSERT--> Monsunwälder
```

The reversal is not a free conclusion. It applies only to explicitly supported passive patterns. Thereafter, the wording, the range of terms, the modality and the direction are examined as well as an active claim proposed directly.

Sentence-specific relation names such as `ZERSTOERT_JAEHRLICH_WALD`, `STIEG`, `ERLEBT_WANDEL_BEZUEGLICH` or `MACHT_AUS` are not included in the global catalogue. Time, frequency and the technical goal belong in own nodes, context fields or a later extended statement model, not in the name of the predicate. A three-digit claim like “Pflanze entzieht Luft Kohlendioxid” is also not learned with loss as any binary `ENTZIEHT`-edge.

The grammatical cause is more closely bound. From

```text
Schwere Maschinen verursachen Bodenverdichtungen und können die empfindliche
Struktur lockerer Waldböden dauerhaft schädigen.
```

no edge `Bodenverdichtungen --KANN_VERURSACHEN--> Schädigung der Waldbodenstruktur` shall be created. `Bodenverdichtungen` is the object of the first predicate and not the cause of the second. Complete number limits at the same time prevent, for example, `24 Millionen` from being falsely proven as part of `1,24 Millionen`.

The global threshold for automatic assumptions remains `0.98`. Two particularly explicit sentence patterns may pass from `0.95` onwards if all deterministic tests are successful: `DIENT_ZU` and `HAT_VORRANG_VOR`. The review metadata identify this narrowly defined exception with `threshold_override: explicit_literal_binding`. For other relations, the threshold is not lowered.

For regression, the same forest review file was checked with 1027 atomic results without a database commit. The purely deterministic shielding initially revealed:

```text
55 valid candidate claims
0 relation proposals
972 candidates blocked by rules
```

The subsequent real local review with `qwen3.5:9b` and memory check took 139.053 seconds and resulted in:

```text
38 automatically accepted
988 automatically rejected
1 deliberately left pending
1027 total
```

The ambiguous wording `Umgang des Menschen mit dem Wald --WEIST_HIN_AUF--> politisch ... aufgeladenes Thema` remained open. Although the local model wanted to accept it, it does not have a deterministic approval rule. This single result shows the intended limit: high automation without necessarily learning a dubious sentence. Neither the forest text nor the knowledge database were changed in this test.

## Qualified claims and causes of origin in 1.4.13

A word literally written in the sentence is not always the complete subject of the claim. The following rate shall not apply to each mountain:

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Vegetation.
```

NSS therefore requires that restrictive adjectives, participatorys and a pre-existing spatial validity be retained in the claim. The Shortened Candidate

```text
Gebirge --BEEINFLUSST--> Vegetation
```

is technically blocked. A later extension of the statement model can show such scopes structured. NSS 1.4.13 does not invent too strong an edge.

On the other hand, pure set words are not a permanent identity. The phrase `Alle Gebirgstypen` produces the node `Gebirgstypen`. The original expression remains in optional diagnostic field `normalized_subject_name_from`.

Origin sentences are stored as active cause:

```text
Deckengebirge entstehen durch starken seitlichen Schub.
starker seitlicher Schub --VERURSACHT--> Deckengebirge

Tektonisches Gebirge, das durch Tektonik entstanden ist.
Tektonik --VERURSACHT--> Tektonisches Gebirge

Durch reine Bruchtektonik entstehen folgende Formen: Blockgebirge.
reine Bruchtektonik --VERURSACHT--> Blockgebirge
```

The reversal is only valid if cause, effect, `durch` and the predicate of origin are clearly bound in the evidence. A modal verb in a later, independent sentence does not convert this explicit cause into `KANN_VERURSACHEN`.

Spatial areas are treated conservatively. An expression like `von den Polarregionen bis in die Tropen` contains two boundary points and a range. The binary claim format cannot save this structure without loss. NSS therefore rejects both a composite range node and a single, cut `REICHT_BIS_NACH` edge. The language variants `VERBREITET_IN` and `IST_VERBREITET_IN` are shown only in one atomic place on the existing relation `TRITT_AUF_IN`.

The first Ollama request now prioritizes quality before completeness. A maximum of 16 candidates are requested per section. For a typical section with 1600 characters it is approximately 14. The reduced cut-off JSON responses and keeps the subsequent second review smaller.

For regression, an existing mountain review file without new extraction and without database commit has been retested:

```text
10 automatically accepted
180 automatically rejected
0 pending
190 total
35.491 seconds
```

Among the confirmed claims are the three causes of origin shown above. Flat-rate climate and vegetation statements, unsuitable area nodes and `MACHT_ZU` proposals were excluded.

## Complete sentence fragments and consistent second review in 1.4.14

NSS 1.4.14 closes two gaps that became visible at the next mountain run. A partial restriction is not yet a complete claim. From

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Niederschlagsverteilung.
```

Therefore, this apparently more precise edge should not arise:

```text
meeresnahe Gebirge --BEEINFLUSST--> Niederschlagsverteilung
```

It leaves away both the westerly zone and the north-south orientation. The test is therefore also looking for restrictive adjectives and participia even if the subname supplied by the model does not appear as an exact string in the evidence.

Also a common genitive object must not disintegrate into a meaningless adjective branch. Neither `östlichen Gebirgsabdachung` nor `Vegetation der westlichen` is taken over from a claim about the vegetation of the western and eastern mountain roofing alone. NSS only stores complete, independently understandable concepts.

For multiline pronouns, the context window now depends on the actual word sequence of the complete evidence. An earlier concept of the same name in the document can no longer be used by mistake as antecedence.

Two narrowly defined claims may be automatically confirmed after all deterministic tests starting from a positive review confidence of `0.95`:

```text
Dämme am Fluss --VERHINDERT--> Überflutung der Felder
gegeneinander drückende Lithosphärenplatten --VERURSACHT--> Gebirge
```

The first exception is for literally and precisely bound `VERHINDERT`, the second only for explicit forms of origin such as `X entsteht durch Y`. The global limit remains `0.98`. The exceptions do not allow for a merely developed causality.

At times, the local AI provided decision `reject`, but justified it with a clear confirmation of the claim. NSS recognizes this internal contradiction and checks the exact candidate separately. If the second answer remains contradictory or technically unusable, the candidate remains open. A justification alone can never force an automatic assumption.

The real re-review of the same mountain review file ran without any further extraction or database commit:

```text
12 automatically accepted
121 automatically rejected
0 pending
133 total
28.777 seconds
```

The shortened climate and vegetation candidates were excluded. The two previously unnecessarily open, literally documented claims were certainly decided against it.

## Complete lists and section boundaries in 1.4.15

The protection rule for missing subject restrictions must not be confused with the scope of an explicit list of origin:

```text
durch reine Bruchtektonik entstehen folgende Formen:
Blockgebirge
Bruchgebirge
Schollengebirge
```

The form supplied by the model is initially effect-oriented, about `Bruchgebirge --ENTWICKELT--> reine Bruchtektonik`. NSS first checks the complete `entstehen durch` pattern and then turns it in the active direction. Previous list entries no longer apply as omitted adjectives of the current entry:

```text
reine Bruchtektonik --VERURSACHT--> Blockgebirge
reine Bruchtektonik --VERURSACHT--> Bruchgebirge
reine Bruchtektonik --VERURSACHT--> Schollengebirge
```

The same procedure receives a fully described cause subject like `gegeneinander drückende Lithosphärenplatten` in a relative sentence.

Text sections remain small for the model request. For the subsequent deterministic evidence check, NSS adds up to two complete sentences from the end of the previous section as a limited, read-only context. For example, if the next section starts with `Je nach ihrer Höhe ... haben sie großen Einfluss`, `sie` can still refer to `Gebirge` from the previous sentence. The context itself does not create additional model candidates.

The formulation `X steht für Y` is not a new technical relation. After a fixed direction check, it is mapped to the existing descriptive relation:

```text
Hügelland --STELLT_DAR--> Ansammlungen von Kleinerhebungen
```

The reverse edge is rejected. `STEHT_FUER` and `STEHEN_FUER` therefore remain only input forms and are not stored as additional relation names.

Ollama can provide a syntactically valid JSON object at the token limit, whose last text field still ends in the middle of the sentence. NSS therefore evaluates `done_reason: length` as incomplete regardless of the JSON validity and repeats the request with a larger limit. A noticeably interrupted justification also triggers the same single consistency check as a contradiction between decision and justification. If she also fails, the claim remains open. Paraphrases the second review only field `evidence_quote`, rejects NSS this paraphrase and retains the evidence that was exactly aligned with the original before the model test.

The real review of the new mountain review file ran again without extraction and without a database commit:

```text
14 automatically accepted
114 automatically rejected
0 pending
128 total
39.591 seconds
```

All six previously wrongly rejected claims were recovered. The open `STEHT_FUER` proposal was classified as `STELLT_DAR`. No new relationship was required.

## Review identity and sentence coverage in 1.4.16

A review file is a comprehensible result and must not be replaced afterwards by a randomly slightly different model run. NSS therefore expressly distinguishes now between reuse and reanalysis:

```text
same source + same content + same analyzer
  ├─ without --force → return the existing review immediately
  └─ with --force    → create a new review with suffix -r2, -r3, …
```

Ollama is not called without `--force`. This prevents the observed case that twelve sections were recalculated for several minutes, but the resulting total was from the older review file. With `--force` both results remain separately verifiable. No previous human or automatic decision is overwritten.

The first extraction remains deliberately conservative. To ensure that a clear claim disappears completely not only because of a change in the model, a limited coverage check follows:

```text
Source chunk
  → run extraction and technical validation
  → find complete sentences with strong relation signals
  → omit sentences that already have a candidate
  → retry extraction only on entirely uncovered sentences
  → validate as usual, merge and remove duplicates
```

Reusable language signals such as `verhindert`, `verursacht`, `erzeugt`, `besteht aus`, `führt zu`, `beeinflusst`, `gehört zu` or `wird bezeichnet` are considered to be highly reusable. The signal never creates an edge itself. It only triggers a second extraction opportunity. Direction, modality, complete concepts, original evidence, relation catalog and local second review remain mandatory.

Example of a previously completely overlooked sentence:

```text
So haben die Dämme am Fluss die Überflutung der Felder verhindert.

Dämme am Fluss --VERHINDERT--> Überflutung der Felder
```

The report makes the additional effort visible:

```text
Coverage check: 1 source sentence in 1 targeted follow-up run
```

## Term reuse during extraction in 1.4.17

Until 1.4.16, only the local second review received an excerpt from the existing memory. This was certain, but too late for the first formulation of the candidates. 1.4.17 therefore searches exclusively for already stored concept names and aliases before each extraction, which occur as a complete sequence of words in the current source section.

```text
existing nodes: Sonne, Wärme, Licht
Source text:          Die Sonne erzeugt Wärme und Licht.
Extraction hint: Sonne; Wärme; Licht
```

The clues only cause Ollama to use the same display names. They are not evidence, do not increase weighting and produce no edge themselves. The following text therefore does not create a match for the existing nodes `Wärme`:

```text
Die Wärmeleitfähigkeit des Materials steigt.
```

`Wärmeleitfähigkeit` remains an independent concept. Similarly, an existing neighbour of `Sonne` may not be added to a new claim if the current source text does not call this connection itself.

Separate general relations are now available for explicit radiation and light statements:

```text
Sonne             --STRAHLT_AUS----------> Licht
Chromosphäre      --ABSORBIERT------------> Strahlung aus der Photosphäre
Luftmoleküle      --STREUT----------------> kurzwelliges Licht
kurzwelliges Licht --WIRD_GESTREUT_DURCH--> Luftmoleküle
```

`STREUT` and `WIRD_GESTREUT_DURCH` describe optical scattering. They are neither aliases nor writing variants of `STEUERT` or `WIRD_GESTEUERT_DURCH`.

## Grammatical roles and node names in 1.4.18

NSS stores directed claims. Therefore, it is not enough that two concepts and the appropriate verb occur in the same sentence: The grammatical roles must match the graph direction.

With passive absorption, the recorded object stands first, but the active graph-nodes is the absorbing medium:

```text
Source:
Strahlung aus der Photosphäre wird in der Chromosphäre absorbiert.

Graph:
Chromosphäre --ABSORBIERT--> Strahlung aus der Photosphäre
```

The reverse edge would falsely claim that the radiation absorbs the chromosphere. 1.4.18 detects the passive shape before normal directional testing and exchanges the endpoints exactly once.

Also a relative sentence must not transfer its designation to an earlier generic term:

```text
Source:
Die Heliumfusion setzt in Form einer gigantischen Explosion ein,
die als Helium-Blitz bezeichnet wird.

correct:
gigantische Explosion --WIRD_BEZEICHNET_ALS--> Helium-Blitz

incorrect:
Heliumfusion --WIRD_BEZEICHNET_ALS--> Helium-Blitz
```

Finally, NSS checks whether removing an article creates an ungrammatical node name. `der strahlende Rest der Sonne` must not be reduced to `strahlende Rest der Sonne` unchanged. Such candidates are discarded, instead of later landing in memory as poorly located dublettes.

## Passive relative clauses and precise roles in 1.4.19

The active absorption direction also applies when the passive is in a relative rate:

```text
Ultraviolett und Röntgenstrahlung, die von der Erdatmosphäre absorbiert werden

Erdatmosphäre --ABSORBIERT--> Ultraviolett
Erdatmosphäre --ABSORBIERT--> Röntgenstrahlung
```

At `beeinflusst`, NSS now additionally checks which noun is actually ruled by the passive predicate. In a sentence of convection cells within a convection zone, this does not accidentally turn the zone into an affected object.

Also similar-looking separable verbs remain separate:

```text
tritt in Wäldern auf  → TRITT_AUF_IN
tritt in die Atmosphäre ein → keine TRITT_AUF_IN-Kante
```

Node names must also be grammatically usable regardless of the source sentence. A `schalenförmigen Zonen` cut out of the dative is blocked. The reusable concept is `schalenförmige Zonen`.

Unique surface shapes are canonized without new meaning:

```text
beinhaltet     → ENTHAELT
löst ... aus   → VERURSACHT
analysiert von → Gegenrichtung UNTERSUCHT
```

## Full nominal phrases and role follow-up run in 1.4.20

A relationship word belongs to the grammatical head of his nominal phrase. A concept embedded in it must not take over the relationship:

```text
Source:
Die durch die Sonnenstrahlung freigesetzte Energie beruht auf Kernfusion.

blocked:
Sonnenstrahlung --BASIERT_AUF--> Kernfusion

Representable:
durch die Sonnenstrahlung freigesetzte Energie --BASIERT_AUF--> Kernfusion
```

The same precision principle applies to later short forms and pronouns. If a source first introduces `dunkle Linien (Absorptionslinien) im Sonnenspektrum` and later speaks only of `den Linien` or `sie`, no general nodes `Linien` may arise. The extraction must reuse the more precise, explicitly substantiated reference term or omit the claim.

A technically recognized role error no longer automatically means that the entire source sentence is lost. NSS records the sentence once in a targeted follow-up run. The local model receives the hint to re-identify sentence object and reference phrase. The new candidate also passes all deterministic exams and the local second review. The follow-up run does not bypass any protection rule.

## Targeted repairs and individual list items in 1.4.21

The role recheck from 1.4.20 is only used for three narrowly defined error classes:

- a false sentence object for passive `beeinflusst`.
- a noun within an attributive addition.
- a too general short form for an anaphoric designation.

General or not clearly repairable modifier errors do not trigger a new model call. In addition, a maximum of two sentences for role correction are recorded per source section. Regularly overlooked sentences with a strong relationship signal remain unaffected by this limitation.

Common list headings are not copied into the first entry:

```text
Source:
SDO beinhaltet die Instrumente EVE, HMI und AIA.

Graph:
SDO --ENTHAELT--> EVE
SDO --ENTHAELT--> HMI
SDO --ENTHAELT--> AIA
```

An additional node `Instrumente EVE` is not created.

## Contiguous source phrases and list approval in 1.4.22

Multipart node names are no longer accepted solely by the fact that every word occurs somewhere in evidence excerpt. The content-bearing words must come from a contiguous nominal phrase. Thus, no artificial generic term `kurzwellige Strahlung` is composed of `kurzwelliger Anteil der sichtbaren Sonnenstrahlung`. Flexion variants within the same phrase remain allowed.

A narrowly defined exception applies to explicit designations:

```text
nach Milanković benannte Zyklen → Milanković-Zyklen
```

The node grammar additionally checks several consecutive adjectives. Mixed forms such as `feine dunklen Streifen` are not an independently usable node name and are technically blocked.

For explicit listings NSS evaluates the group size on the basis of the original candidate. A document extended by the local second review may no longer inadvertently remove this group affiliation. The exception remains narrow: it applies only to `ENTHAELT` and `BESTEHT_AUS`, at least two parallel entries, a positive model decision and at least `0.95` test reliability.

## Parenthetical phrases and approval at 0.95 in 1.4.23

The phrase test considers an explanatory bracket addition as a possible interruption of the same nominal phrase. For this purpose, elements of the candidate must be documented before and after the parenthesis and the complete sequence of words must remain coherent after the explanation has been hidden. So the head `Anteil` in `kurzwelliger (violetter und blauer) Anteil der Sonnenstrahlung` is necessarily retained.

The node grammar also determines the first noun head behind several adjectives. Dependent weak endings from a source with articles may not be entered unchanged in an articleless node name.

`ANALYSIERT` is treated as `UNTERSUCHT`. Passive shapes are turned into the active graph direction before the normal source check. This does not create a new relationship meaning.

The narrowly defined threshold `0.95` also includes:

```text
Konvektionszellen --WIRD_BEEINFLUSST_VON--> Rotation der Sonne
Heliumschalen-Brennen --DAUERT--> 20 Millionen Jahre
Sonnenfinsternisse --VERURSACHT--> Furcht
```

For the last example, the evidence must explicitly contain the active verb clip `löste … aus`. A thematic proximity or a stored neighbor is not enough for any of these approvals.

## Grammatical roles in the Sun test run from 1.4.24

NSS now separates the role of a term from its mere proximity to a relationship word. Three typical cases show the difference:

```text
Source: Energie beruht auf Kernfusion in der Proton-Proton-Reaktion.
correct: Energie --BASIERT_AUF--> Kernfusion
blocked: Kernfusion --BASIERT_AUF--> Proton-Proton-Reaktion

Source: Durch Rayleigh-Streuung in der Erdatmosphäre wird Licht gestreut.
correct: Licht --WIRD_GESTREUT_DURCH--> Rayleigh-Streuung
blocked: Licht --WIRD_GESTREUT_DURCH--> Erdatmosphäre

Source: Die Rotation wird über die Dopplerverschiebung bestimmt.
correct: Rotation --WIRD_GEMESSEN_MIT--> Dopplerverschiebung
blocked: Rotation --WIRD_BESTIMMT_VON--> Dopplerverschiebung
```

Location information is also limited to the level directly mentioned. No direct `BEFINDET_SICH_IN`-edge to the Milky Way follows from `nahe dem Rand des Orionarms der Milchstraße`. The genitive describes here the owner of the immediately mentioned place.

`UNTERSUCHT` and `WIRD_BEZEICHNET_ALS` receive the same narrowly defined `0.95` acroval as other literal and unambiguously directed relations. All technical checks must pass first, including source evidence, node names, grammatical roles, direction, modality and comparison with memory.

## Qualified short forms and event subjects from 1.4.25

A later short form must not lose the already documented technical scope:

```text
Source: Der Ionisationsgrad von Wasserstoff fällt ab. Er hängt von Temperatur ab.

Ionisationsgrad von Wasserstoff --HAENGT_AB_VON--> Temperatur
```

In the case of an explicit bracket definition, the same applies to designations:

```text
dunkle Linien (Absorptionslinien) ... sie werden Fraunhoferlinien bezeichnet

Absorptionslinien --WIRD_BEZEICHNET_ALS--> Fraunhoferlinien
```

Inversely, a genitive concept does not take over the effect of the parent event:

```text
Source: Die Entwicklung des Teleskops führte zur systematischen Erforschung.

blocked: Teleskop --FUEHRT_ZU--> systematische Erforschung
correct: Entwicklung des Teleskops --FUEHRT_ZU--> systematische Erforschung
```

In a directly bound scattering mechanism, NSS separates a subsequent location addition from the reusable mechanism name. NSS extracts the node `Rayleigh-Streuung` for `WIRD_GESTREUT_DURCH` from `Rayleigh-Streuung in der Erdatmosphäre`.

If a model rejection contradicts the already deterministically tested direction of passive absorption or if it itself repeats an explicit statement of similarity, only this candidate will be re-examined. Positive, clearly directed `AEHNELT` and `HAENGT_AB_VON` claims can be adopted according to all protection rules from `0.95`.

## Compact value, change and space relations from 1.4.26

The Sun test run showed several good claims, whose verbs so far were only available as new proposed relations. NSS now uses ten general forms:

```text
BETRAEGT              BILDET_ZENTRUM_VON
ERHOEHT_SICH_UM       LIEGT_OBERHALB_VON
ERREICHT              ERSTRECKT_SICH_IN
DRINGT_EIN_IN         ZERLEGT
VOLLENDET             DOMINIERT
```

The direction is checked against the literal sentence. Examples

```text
Ionisationsgrad von Wasserstoff --BETRAEGT--> fast 80 %
Chromosphäre --LIEGT_OBERHALB_VON--> Photosphäre
Neutrinos --ERREICHT--> Erde
Instabilität --ZERLEGT--> Magnetfeldbündel
```

A reflexive change in quantity remains separate from a transitive influence:

```text
Source: Der Massenanteil hat sich um einige Prozentpunkte erhöht.
correct: Massenanteil --ERHOEHT_SICH_UM--> einige Prozentpunkte
incorrect:  Massenanteil --ERHOEHT--> einige Prozentpunkte
```

Self-edges are not used as a substitute for missing property representation. `Sonne --WIRD_ROETLICHER--> Sonne` is therefore technically rejected. Likewise, `von A bis B` remains indivisible. NSS must not only learn from it `X --ERREICHT--> B`. Restrictions such as `im Mittel` must be maintained, otherwise the claim will be blocked.

`ABSORBIERT`, `WIRD_GEMESSEN_MIT` and the new literal relations can be assumed with positive local second review from `0.95`. All nodes, roles, directional, modality and evidence checks remain upstream.

## Unique cross-type concepts from 1.4.27

Analyzers purposely supply predominantly the neutral node type `concept`. This must not lead to an already existing `Wasser [substance]` being created again later than `Wasser [concept]`. The atomic learning path therefore works in this order:

```text
generic claim: Wasser [concept]
        │
        ├─ concept Wasser exists → reuse this exact type match
        ├─ one other exact match → reuse the specialized node
        ├─ several matching types → stop and report ambiguity
        └─ no match → create a new concept node
```

Only the generic learning path receives this resolution. `node get-or-create TYPE NAME` remains a conscious type-accuracy administrative operation. Thus existing clients are not surprisingly reinterpreted.

The memory check of the Ollama analyzer also searches for all types at `concept`. A unique special node is used as a known term. Several canonical hits, however, become visible as `automatic_guard` and remain open for manual testing. The memory continues to provide no evidence for the claim. It only helps with the identity resolution.

Existing duplicates are not automatically changed. They can be checked with `node duplicate list` and can only be combined by a separate preview/commit process. Also a approved cross-type merge is blocked in different names, self-edges or evidence conflicts.

## Compatibility

Up to 1.4.28 the SQLite Schema version remained unchanged. 1.4.29 adds Schema 2 and `nss-learn/2` for [structured claims qualifiers](qualified-claims.en.md). `nss-memory-context/2` is an internal read-only object between Orchestrator and local second review, not a new writing contract of the C++ core. The protocols `neurofs-analyzer/1`, `neurofs-learn/1`, `nss-review/1` and the existing MCP tools remain compatible.

NSS 1.4.27 does not change any schema or protocol versions. A learning report can show the actual re-used special node type in the generically requested type `concept`. This is not a new field meaning, but the dissolved identity of the claim.
