# Version history from 0.1 to 1.4.29

[Deutsch](version-history.md) · [Documentation](README.md)

This file captures the development steps. The GitHub homepage only shows the current status, so that new readers do not have to navigate through historical details first.

## 1.4.29 – Independent final audit and source checks

- On 16 December, audit v49 introduced neutral identifiers throughout the response schema, readable candidate fields and a complete category check. The thresholds stayed fixed. All seven original wood cases passed, bringing the full result to 20 of 25. Five different cases reopened. Earlier controls were only partly blind because their identifiers could reveal the expected answer. [Measurements and limitations](validation-wood-audit-20261216.en.md).
- The earlier wood follow-up added `WIRD_EINGELAGERT_IN`, complete change events, separate conditions for adjacent sentences and possible transfer without an accompanying process. Both model stages receive verifiable sentence references. Rechecks use the original text. Extraction v54, second review v76 and audit v45 retained the existing thresholds. [First full wood audit](validation-wood-final.en.md).
- The first wood recheck preserved more evidence by recognizing bounded component lists, property owners, purpose and modality. Both catalogs gained `KANN_AUFNEHMEN`, `KANN_ABGEBEN` and `KANN_ZERLEGEN`. Broad classifications remain category assignments. Extraction v51, second review v71 and audit v42 used unchanged thresholds. [Initial wood results](validation-wood.en.md).
- After the stability tests, NSS added checks for references in longer excerpts while keeping the original quote intact. Preliminary review and audit both flag missing process conditions. Ambiguous clauses remain deferred. Audit v41 invalidates earlier approvals. [Longer excerpts](qualified-claims.en.md#references-within-longer-excerpts).
- Short chains of references preserve who performs a task, the named process and its scope across sentences. The independent review uses full quotations and a deterministic rendering of the relevant sentence structure. Shared nouns and property owners survive list expansion. [Examples and limits](qualified-claims.en.md#references-across-multiple-sentences).
- A full sentence can yield another candidate when the model gets it wrong, even on a recheck of the same original file. Explicit process conditions and owners remain attached. The catalog now includes `LIEFERT`, `BEWERTET`, `ERGAENZT`, `SCHUETZT`, `STABILISIERT` and `KANN_STABILISIEREN`. The thresholds stayed fixed. [Examples](qualified-claims.en.md#recover-supported-knowledge-after-an-incorrect-model-proposal).
- Schema 2 and `nss-learn/2` add [structured qualifiers](qualified-claims.en.md) for molecular composition, counts, degree, conditions, frequency and scope.
- Size ranges retain their endpoints, units and technical context. Adjacent sentences can refer back to an unambiguous subject. Grammatical checks prevent assigning the composition of one subject to another.
- Ollama reviews must pass `review audit`. A direct Ollama call with `--commit` first creates a review and cannot bypass that audit.
- Before automatic acceptance, fixed rules check for lost conditions, qualifications, comparisons, quantities and owners. They also flag confusion between a part and the whole, a state and a location, or the grammatical roles.
- NSS restores explicit approximations, measurement conditions and unambiguous property owners from the source, then repeats the checks.
- `review recheck --pending-only` processes open items and copies the prior manual and automatic decisions into a new review.
- `KANN_DIENEN_ALS`, `BESITZT`, `ENTSPRICHT` and `REGULIERT` extend the catalog. Narrow source patterns have specific rules for modality, direction and scope.
- NSS can recover a missed phrase such as “X kann als Y eingesetzt werden” before the second review. An unspecified “Material” still requires manual review.
- A value may inherit the only scale explicitly named in the immediately preceding sentence. Coordinated properties retain their common owner.
- A positive verdict below the audit threshold can trigger one independent recheck for explicit possible uses or restored references. Negative verdicts, error codes and the unchanged threshold still apply.
- The independent local audit compares the other approvals with the exact quote. Surrounding text may only resolve a reference explicitly present in that quote.
- common model variants such as `GIBT_HIN_AUF` and “wird als … verwendet” are shown on stable catalog relations,
- only flagged claims are reopened. Safe and rejected decisions remain.
- a decision fingerprint with proof and a comparison of the audit version prevent the commit with an outdated approval,
- potential gaps in coverage will be specifically extracted again and new safe candidates will only be added as open review points,
- `BEWEGT` describes directed physical movement with explicitly named object. Indeterminate “Material” is not guessed on the basis of the theme. The distinction of physical and pictorial significance requires a human decision for the time being. A high model value alone is not enough. Fully bound penetration rates receive a limited audit source verification without making a subsequent possible action a fact.
- Individual audit objections to allegedly swapped fields or quantities in node names can be independently checked exactly once if a complete source evidence and all previous protection rules match. Both model verdicts are preserved. Further objections or a new rejection prevent the approval.
- The memory check reads older Windows umlautbytes in relation names limited and logged without rewriting inventory data. Failed and switched off comparisons are shown separately from `new`, also in the display of older review files. Internal memory format: `nss-memory-context/2`.
- Predominant composition, hardly any immediate changes and adjacent property maxima retain proportion, effect and conditions. Quantities are not distributed unchecked by enumerations. Lost recording comparisons and partial whole changes in scattering prevent an automatic approval.
- Fully documented qualified claims are additionally extracted from narrowly defined source patterns in the event of omissions and pass the same tests. Term keys in memory check correspond to the core. `ß` and `ss` are not equated unchecked.
- In the case of explicitly named changes, a concept from the follow-up sentence must not be used as a cause. The preliminary review, approval and final audit block such role changes as well as lost “kann/können”. No substitute causer is guessed and no new automatic approval is introduced.
- The complete evidence check in the audit also detects simple developmental principles and active influence rates. Full event and owner details are retained. A positive model is dictated and all previous meaning tests are still necessary. Model values and general limit values are not changed.
- Material alternatives with “oder” are not approved as several unrestricted compositions. In the case of affected properties, the full owner reference is retained. A closely documented pluralic reference can be supplemented from the original text. Old incomplete approvals are blocked in the audit regardless of the model value.
- Clearly abbreviated objects of use receive back their documented descriptions, about `leichte künstliche Fliegen` and `spezielle Schnur`. The change is logged. General concept and more precisely described subject are not merged. Local alternatives such as “am oder nahe dem” are not approved as a single situational relationship.
- Clear recap sentences retain their original concept. A narrowly recognized objection to memory type `concept` can be checked independently once. Both judgments remain unchanged. Expressly “eng verbundene” concepts retain `degree: strong`, without deriving identity or causality from it.
- Extract prompt `nss-ollama-de-v48`, review prompt `nss-ollama-review-de-v65`, final audit `nss-quality-audit-de-v36`,
- The auditor receives only the claims with meaning, limitations and supporting evidence. Storage types, extraction values and previous judgments are retained internally and are not sent as alleged source claims. Recording including resumption and qualitative association strength are explained in the review job. Thresholds and model veto remain unchanged.
- Closely recognized misunderstandings about several activities or explicitly related terms can be checked once with original text components. Both judgments remain visible. No new edges emerge from them.
- The audit output format allows `pass` only with empty error list. If a model answer still contradicts this contract, the claim remains open. Errors are neither deleted nor overruled by a high confidence.
- Simple requirements such as “Angeln erfordert Geduld und Aufmerksamkeit” receive a complete audit source verification, also on other topics. Alternatives, conditions, abbreviated descriptions and unclear references remain excluded. Model verdict and existing thresholds remain binding.
- The [5,000-word steel test](validation-steel-5000.en.md) checks the complete learning path on an isolated database. Corrections separate components of compound words, keep descriptions in their part of the sentence and protect against unnamed effects as well as the confusion of an act with its object. Restricted procedural consequences remain within their scope. `KANN_ERSCHWEREN` explicitly preserves possible difficulties.
- Schematic 2 with transactional migration. Use qualified learning plans `nss-learn/2`.


The follow-up also receives strength, local scope and fist value notes, checks roles/causes according to their catalog meaning, and extends the limited audit to fully documented values and claims qualifications. An explicit withdrawal of an earlier model failure decision is distinguished from current objections. Full source checks get their own, logged approval path without raising the model value. Sample quantities without quantity scope are blocked. The independent verification does not assume any previous faulty model response. The water-full audit still has an open point. [Test level and limits](release-1.4.29.en.md#confidence-and-quantity-scope) are part of the result of this development. The new sandtext showed further gaps in scope and grammatical roles. Their editing and the remaining test requirements are also in the release notes.

## 1.4.28 – UTF-8 in the Windows terminal

- the PowerShell launcher switches the Windows console to UTF-8 before the core call,
- Direct `nss.exe` calls also set input and output code page to UTF-8,
- an end-to-end test tests a node name with umlauts over the complete PowerShell launcher,
- no change to database schema, stored display names, score calculation, learning logic or public protocols.

## 1.4.27 – Reuse concepts across types and review duplicates

- generic `concept` claims use a uniquely existing, exactly the same-named special node again,
- several type candidates of the same name remain visible and will not be guessed,
- the local memory check includes all node types in terminologies,
- `node duplicate list` reports existing name duplicates without write access,
- `node merge` requires an additional `--allow-cross-type` for different types. Target type, preview, self-edge protection and evidence conflict examination are retained,
- Unchanged extraction and testing prompts, unchanged SQLite scheme 1 and compatible public protocols.

## 1.4.26 – Relation vocabulary, self-links and values

- ten general forms of relations replace sentence-specific proposals from the Sun test run,
- reflexive change in quantities remains separate from transitive influences,
- Self-edges from property changes are technically blocked,
- average time data do not lose their limitation,
- Passive absorption and explicit measurement methods receive after complete technical examination the special approval threshold `0.95`,
- Extract prompt `nss-ollama-de-v30`, review prompt `nss-ollama-review-de-v38`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.25 – Short forms, event subjects and mechanisms

- unique pronoun evidence records retain fully qualified technical concepts,
- explicit bracket definitions repair a later generic short form for designations,
- obsessed concepts do not assume the causal relation of their parent event,
- Local additions are separated from directly bound scattering mechanisms.
- Technically contradictory model rejections of passive absorption and literal resemblance are re-examined.
- `AEHNELT` and `HAENGT_AB_VON` receive the special approval threshold `0.95` after complete technical examination.
- Extract prompt `nss-ollama-de-v29`, review prompt `nss-ollama-review-de-v37`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.24 – Scattering, measurement and naming

- `BASIERT_AUF` distinguishes the grammatical subject from the complement behind `auf`,
- `WIRD_GESTREUT_DURCH` only binds the direct scattering mechanism and not its location.
- nested genitive owners do not become direct destinations,
- passive determination `über` a procedure is normalized to `WIRD_GEMESSEN_MIT`.
- clearly directed `UNTERSUCHT` and `WIRD_BEZEICHNET_ALS` claims can be automatically accepted after positive examination from `0.95`.
- the review consistency check no longer falsely recognises general source descriptions as a contradiction.
- Extract prompt `nss-ollama-de-v28`, review prompt `nss-ollama-review-de-v36`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.23 – Parentheses and the 0.95 threshold

- explanatory brackets may be bridged within a single supported nominal phrase without skipping their noun head.
- the declination test records several adjectives before the same noun.
- active and passive analysis formulations are standardized to the stable relation `UNTERSUCHT` and its active direction,
- clearly bound influence, duration and active `löst … aus` claims receive a special approval threshold of `0.95`,
- conflicting grounds for rejection of explicit designations are re-examined.
- Extract prompt `nss-ollama-de-v27`, review prompt `nss-ollama-review-de-v35`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.22 – Contiguous source phrases and lists

- multi-part node names must come from a coherent source phrase.
- grammatically damaged adjective sequences are blocked before learning,
- explicit designation forms such as `nach Milanković benannte Zyklen` remain canonizable,
- an extended review record no longer loses the original enumeration group and thus the narrowly defined secure approval,
- Extract prompt `nss-ollama-de-v26`, review prompt `nss-ollama-review-de-v34`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.21 – Targeted rechecks and individual list items

- Role repairs are limited to three clearly correctable error classes,
- a maximum of two sentences for role correction per section are added to the follow-up run,
- general modifier errors do not cause additional model calls,
- common plural prefixes in named lists are removed from the first single node,
- Extract prompt `nss-ollama-de-v25`, review prompt `nss-ollama-review-de-v33`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.20 – Complete noun phrases and role checks

- a concept within an attributive addition can no longer take over the main predicator of the sentence,
- complete, reusable nominal phrases may be retained as nodes if a reduction would change the claim.
- anaphoric short forms are blocked if the source contains a more precise explicit reference term.
- certain technically recognized grammatical role errors receive precisely a targeted post-extraction test,
- Extract prompt `nss-ollama-de-v24`, review prompt `nss-ollama-review-de-v32`, unchanged SQLite schema 1 and compatible public protocols.

## 1.4.19 – Passive voice in relative clauses

- Passive absorption is also correctly transferred in relative sentences and enumerations in the active direction,
- the passive influencing test binds `beeinflusst` to the actual sentence object instead of to a previously mentioned place,
- `tritt ... ein` is no longer interpreted as occurrence `TRITT_AUF_IN`,
- article- and casus-dependent adjectives are blocked as unsuitable independent node names,
- `BEINHALTET` is shown on `ENTHAELT`, `LOEST_AUS` on `VERURSACHT` and the passive form `ANALYSIERT_VON` on the active opposite direction `UNTERSUCHT`,
- `BERECHNETE`, `BEZWEIFELTE` and `VOLLENDETE` are normalized as time-independent proposed relations,
- Extract prompt `nss-ollama-de-v23`, review prompt `nss-ollama-review-de-v31`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.18 – Passive absorption, names and grammar

- passive absorption is deterministically transferred into the active graph direction: `X wird in/von Y absorbiert` returns `Y --ABSORBIERT--> X`,
- already correctly directed absorption candidates are not turned around again,
- in the case of relative designation sentences, only the direct reference term prior to `der/die/das ... als ... bezeichnet wird` shall receive the relation.
- an earlier, wider sentence subject is technically rejected as a false relations carrier,
- Node names, which retain a false German adjectives by omitting `der` or `das`, shall be blocked before automatic acceptance,
- Extract prompt `nss-ollama-de-v22`, review prompt `nss-ollama-review-de-v30`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.17 – Reuse known terms and distinguish forms of radiation

- Canonical concepts and aliases occurring literally in the source section are determined from the memory before the first Ollama request read-only,
- No more than 24 matching display names serve as mere write instructions. They are expressly not a supporting evidence and do not allow for invented connection,
- the comparison works with complete word sequences, so that the existing nodes `Wärme` is not derived from `Wärmeleitfähigkeit`,
- the relation catalog supplements `STRAHLT_AUS`, `ABSORBIERT`, `STREUT` and `WIRD_GESTREUT_DURCH`, including the optical opposite direction.
- `WIRD_GESTREUT_DURCH` remains separate from `WIRD_GESTEUERT_DURCH`,
- the forms `beruht auf`, `erfolgt durch`, `liegt in`, `freisetzt`, `abstrahlt` and `emittiert` are depicted on stable canonical relations,
- Extract prompt `nss-ollama-de-v21`, review prompt `nss-ollama-review-de-v29`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.16 – Reuse reviews and find missed sentences

- an identical `--review` call with already existing review file returns it immediately and does not start a new Ollama analysis,
- the output explicitly identifies the reuse with `existing_review_reused: true` or an understandable terminal line,
- `--force` creates an independent follow-up order with Suffix `-r2`, `-r3` etc., instead of overwriting an older review file unnoticed,
- a deterministic coverage check searches for complete source sentences with strong relations signals for which neither a valid nor a locked candidate exists,
- only these sentences are analysed once specifically. Won candidates pass through the same technical and local second review as in the first round,
- Reports supplement `coverage_sentence_count`, `coverage_retry_count` and reuse `existing_review_reused`,
- Extract prompt `nss-ollama-de-v20`, review prompt `nss-ollama-review-de-v28`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.15 – Lists of causes, context and model replies

- subsequent entries of an explicit genesis list are no longer rejected as supposedly shortened subjects after the direction normalisation,
- fully described causes remain in relative sentences,
- the deterministic evidence check receives up to two sentences of limited context from the previous text section without creating additional model candidates.
- `STEHT_FUER` and `STEHEN_FUER` are canonized to `STELLT_DAR` after a fixed directional test
- Ollama responses with `done_reason: length` are treated as incomplete even for syntactically valid JSON and repeated with greater output limit,
- clearly cut justifications trigger a single candidate examination and remain open in the event of a further failure,
- paraphrased or shortened returns of the already exactly validated evidence no longer replace the literal original evidence,
- the final, read-only mountain review returned 14 automatically confirmed and 114 automatically rejected results for 0 open candidates. Run time 39.591 seconds and no further extraction,
- Extract prompt `nss-ollama-de-v19`, review prompt `nss-ollama-review-de-v27`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.14 – Conditions, ownership and a second mountains test

- Partially preserved subject descriptions are no longer accepted if further restrictive adjectives, participia or spatial validity are missing.
- Adjective branches of common genitive objects are not learned as independent objectives of impact,
- multi-line evidence are positioned in the original text at their actual sequence of words, so that pronouns are not connected to an earlier concept of the same name.
- clearly and precisely documented `VERHINDERT` as well as explicit causes of origin may be automatically confirmed after all deterministic tests starting from `0.95` instead of only starting from `0.98`,
- if the decision and justification of the local second review contradict each other, this particular candidate will be re-examined separately. A still contradictory result remains open,
- the real, read-only mountain review returned 12 automatically confirmed and 121 automatically rejected results for 0 open candidates. Run time 28.777 seconds and no further extraction,
- Extract prompt `nss-ollama-de-v18`, review prompt `nss-ollama-review-de-v25`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.13 – Preserve qualifications and causes

- Restrictive adjectives, participia and predetermined location of a subject shall not disappear during automatic extraction.
- universal determinants such as `alle` and `sämtliche` are removed from the canonical node names, while the original model value remains comprehensible,
- explicit forms such as `X entsteht durch Y`, `X, das durch Y entstanden ist` and `Durch Y entstehen folgende Formen: X` are transferred to the uniform active edge `Y --VERURSACHT--> X`,
- a later, grammatically independent modal set does not weaken a previously clearly claimed cause of origin.
- `VERBREITET_IN` is canonized to `TRITT_AUF_IN`. Non-atomically representable `von … bis …` ranges and the non-specific relation `MACHT_ZU` remain technically blocked,
- the first Ollama extraction prioritizes quality and requires a maximum of 16 candidates per section instead of up to 40.
- the real, read-only mountain review returned 10 automatically confirmed and 180 automatically rejected results for 0 open candidates. Run time 35.491 seconds and no further extraction,
- Extract prompt `nss-ollama-de-v17`, review prompt `nss-ollama-review-de-v23`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.12 – Canonical relations and direction

- frequent effect, location, creation and description predicates were standardized as reusable relations in Python and Core catalogs,
- Passive model forms for causation, supply and irrigation are transferred to a stable active graph direction before testing and their endpoints are switched accordingly.
- set-specific relation names with built-in time, frequency or object information as well as non-loss-free binary representational predicates are technically blocked,
- Causal candidates examine the actual grammatical owner of the predicate. Coordinated follow-up rates do not create a false cause.
- Count records use complete numeric boundaries, so `24` cannot be confirmed as part of `1,24`.
- Clearly literal `DIENT_ZU` and `HAT_VORRANG_VOR` bindings may be automatically confirmed after positive local second review from 0.95. The global standard remains 0.98,
- a true, read-only re-review of the forest review file resulted in 38 automatically confirmed, 988 automatically rejected and only one consciously open candidate with a total of 1027 results. No claim was saved,
- Extract prompt `nss-ollama-de-v16`, review prompt `nss-ollama-review-de-v20`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.11 – Prevent a relation from leaking into another clause

- existing relation names are only vocabulary. A known or approved name still needs a suitable predicate word in the current evidence,
- Safety relations to deletion have an explicit text verification and can no longer be transferred to thematically foreign forest sentences,
- `FUEHRT_ZU` and `KANN_FUEHREN_ZU` examine cause and sequence in normal sentence position, relative sentences, verb clips and with previous sequence,
- `WIRD_GEPRAEGT_VON` is bound to the grammatical patient. Previous enumerations and subsequent genitive owners are excluded.
- single context-dependent alternates such as `Ausdruck`, `Form` and `Entwicklung` are technically blocked in automatic analyses,
- coordinated organizational names remain atomically. Components of a name no longer become independent acting subjects,
- `GEPRAEGT_DURCH`, `GEPRAEGT_VON` and `WIRD_DURCH_GEPRAEGT` are shown on `WIRD_GEPRAEGT_VON`, `VERMINDERT` and `VERMINDERN` on `VERRINGERT`
- the real 1.4.10-forest test run has been exclusively re-shielded reading: of 1027 individual atomic results, 32 automatically checkable claims remain, a claim without automatic approval, 43 proposed relations and 950 technical barriers. A duplicate was merged,
- Extract prompt `nss-ollama-de-v15`, review prompt `nss-ollama-review-de-v19`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.10 – Sentence roles and forest regression test

- automatic acceptance uses a more stringent term anchoring. Normal bendings are allowed, only the same beginnings of words are not allowed.
- single, downgraded property words are technically separated from the Ollama pipeline, but remain possible for manual core input,
- `gemäß dieser Definition` triggers the same contextual obligation as other ascribed or restricted claims:
- `kaum`, `nur wenige`, `nicht ausschließlich` and typical frequencies for structural claims must not disappear silently from the claim.
- structural predicates and `ERMOEGLICHT` are bound to their actual grammatical owners. Passive designations additionally examine their subject,
- a later modal verb does not alter a previously explicitly claimed cause. Thus `X verursacht Y und kann Z ...` remains claimed for the first claim,
- safe variants for designation, occurrence, embossing and influence are shown on the existing catalogue. Auxiliary verb, adjective and faulty passive relations are no longer offered as new groups.
- Suspended composites such as `Mimosen- und Caesalpinaceen-Arten` are decomposed atomically and with complete common basic word,
- The old forest test run was exclusively screened with 1.4.10: 34 automatically releaseable claims and four non-automatically releaseable claims remain open from 1000 saved candidates. 89 proposed relations remain open. By atomic division the new shielding contains a total of 1012 results,
- Extract prompt `nss-ollama-de-v14`, review prompt `nss-ollama-review-de-v18`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.9 – List scope and duplicate claims

- pre-existing names with colon apply only to the concept described directly. Subsequent list entries do not inherit the designation.
- Reflexive predicates of change without grammatical object are rejected as inappropriate directed proposed relations,
- purely grammatical indeterminate articles are removed from candidate names controlled, the actual display name is retained,
- The equivalent objects from the same evidence are merged only if one form occurs literally and the other is a recognizable reconstruction. Explicitly coordinated objects remain separate claims,
- the real 1.4.8 race was checked retrospectively without database change: 13 claims remain automatically verifiable, 25 candidates are technically blocked and no proposed relation remains open,
- Extract prompt `nss-ollama-de-v13`, review prompt `nss-ollama-review-de-v17`, unchanged SQLite schema 1 and compatible existing protocols.


## 1.4.8 – Membership and grammatical roles

- literal `X gehört zu Y` has an exact subject/object check and can be automatically assumed with positive local second review,
- Exchanged candidates, who are only tribe-like or taken over from a supplement, are technically rejected.
- `Alle X sind Y` and `X ist eine Familie von Y` are shown on `UNTERART_VON`,
- `X wird Y genannt` is classified as `WIRD_BEZEICHNET_ALS` and re-examined for its direction.
- explicit roles in copula sentences and leading `als` phrases are recognized as `DIENT_ALS`,
- the use of a patch like `genutzt` is recorded. Only possible role is technically rejected without appropriate possible relation.
- Extract prompt `nss-ollama-de-v12`, review prompt `nss-ollama-review-de-v16`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.7 – Roles, purposes and modality

- Uses as a role are classified as `DIENT_ALS`, uses for a purpose as `WIRD_VERWENDET_FUER`,
- a modal word such as `kann` only influences its grammatical predicate and not the whole sentence,
- separate verb forms such as `trat ... auf` and affiliation formulations such as `gehört zu` are technically recognized,
- `GEHOERT_ZU` and its flexion version are compatible with `IST_ZUGEORDNET_ZU` canonized,
- passive evidence of use shall be provided with an additional subject role check.
- Extract prompt `nss-ollama-de-v11`, review prompt `nss-ollama-review-de-v15`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.6 – Direction of naming relations

- `WIRD_BEZEICHNET_ALS` now checks the grammatical description page around `als`,
- the wrong reversal from `Diese Systeme werden als Supercomputer bezeichnet` is technically blocked before an automatic assumption,
- the control runs both at the first shielding and after the local second review,
- correct passive, active and pre-existing designation forms shall be permitted.
- Extract prompt `nss-ollama-de-v10`, review prompt `nss-ollama-review-de-v14`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.5 – Verify the original file and repair evidence

- File reviews reload the original file and check the stored SHA-256 contentshash before each evaluation,
- a modified or no longer available original file safely terminates the re-review, instead of checking old candidates against another content,
- older evidence shortened with omission points will only be replaced by the complete original set if exactly one unique find is found.
- In addition, automatic assumptions require that their evidence is actually present in the verified test section and does not contain any omission points.
- Constructions such as `zwischen Servern und Clients` remain together in atomic splitting. Individual participants may not appear as an enabled process,
- context-dependent concepts and non-received option such as `kann steuern` remain open for manual testing,
- new review files document section size and section number,
- Extract prompt `nss-ollama-de-v10`, review prompt `nss-ollama-review-de-v13`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.4 – Antecedents and automatic approval checks

- common time, number and word variants are canonized to a few general relations such as `ENTWICKELT`, `VERWENDET`, `SPEICHERT`, `VERARBEITET`, `FUEHRT_AUS`, `STEUERT`, `KOMBINIERT` and `WIRD_BEZEICHNET_ALS`,
- object-specific `IST_EIN_<KLASSE>` suggestions can only be safely classified as `INSTANZ_VON` if the object is suitable,
- unique pronouns receive an exact related evidence with the previous antecedence set,
- a second deterministic barrier controls any automatic assumption proposed by the model.
- Custom relations remain manual regardless of model evaluation,
- additional role checks block objects from subordinated purpose and quantified set phrases as well as universal claims from limited negation,
- the final statistics are calculated from the actual merged review file and clearly separated from the intermediate stage.
- Extract prompt `nss-ollama-de-v9`, review prompt `nss-ollama-review-de-v12`, unchanged SQLite schema 1 and compatible existing protocols.

## 1.4.3 – Polarity, evidence and rollback

- the review only asks if the visible source evidence bears the displayed directed triple. An approval is not an assertion of absolute truth,
- in the event of technical uncertainty, a candidate cannot be learned as a precautionary measure.
- lexical proposed relations are no longer displayed as semantic matching and do not have a preselected default value,
- each interactive assignment shows description, polarity, basis, modality and direction and requires a second confirmation,
- new custom relations explicitly question positive/negative polarity. Negative relations need an existing positive basis,
- Relations descriptions with less than 12 characters or less than two words are rejected,
- `review rollback` first validates a read-protected preview and can remove the exactly assigned learning run after automatic backup atomically,
- older affected edges are recalculated from remaining evidence. Only new isolated edges, orphaned nodes, unused sources and relations created in this review are removed.
- `review <job-id>` is again a valid short form for the interactive review,
- new additive report protocol `nss-learn-rollback-report/1`, continued SQLite schema 1 and compatible existing learning and MCP contracts.

## 1.4.2 – Group decisions and lists

- open proposed relations are displayed grouped by relation name,
- a validated group decision can attribute, reject or accept all remaining open occurrences atomically after one-off catalog approval.
- unknown projected relations are examined by the local second review for source fidelity. Their assessment is exclusively advisory,
- any deterministically valid proposed relation remains open up to a human group decision and cannot be discarded by the model.
- explicit structural listings with `BESTEHT_AUS` or `ENTHAELT` may only pass automatically under tight group and supporting conditions from `0.95` onwards.
- additional locks detect separated preposition, posesive and time fragments,
- Owner names within a larger word group are no longer accepted as subject of `ENTHAELT` or `BESTEHT_AUS`.
- a relationship word must no longer cross over to an object from a later coordinated predicate,
- `BEEINFLUSST_VON` is safely normalized to `WIRD_BEEINFLUSST_VON`,
- Review prompt `nss-ollama-review-de-v11`, unchanged extraction with `nss-ollama-de-v8`,
- unchanged SQLite schema and still no database change through analysis, review or group display.

## 1.4.1 – Recheck existing candidates

- `review recheck` checks existing candidates with current rules without repeating the slow first Ollama extraction,
- derived review file remains traceable over `parent_job_id`. The original and knowledge database remain unchanged,
- identical re-review calls use the existing result again,
- Memory classifications are deterministically limited against exact or declared inverse edges,
- a language model can no longer force `supports_existing` or `contradicts_existing` without matching edge,
- identical claims and proposed relations are merged within a learning mission.
- secure relations variants are assigned to the existing catalog before the second review,
- additional locks detect incomplete brackets, number and sentence fragments as well as coordinated objects without a common reference word,
- Extract prompt `nss-ollama-de-v8` and review prompt `nss-ollama-review-de-v8`,
- incomplete responses from the local second review are safely taken over as manually open after three attempts, instead of canceling the entire job,
- Unchanged SQLite schema and continued atomic supervised learning.

## 1.4.0 – Memory-based classification

- first Ollama extraction remains completely independent of existing knowledge,
- read-only memory check only after deterministic prevalidation,
- limited context of exact nodes/alias reference points, same edge, evidence counts and at most eight adjacent edges.
- separate classification as new, confirming, contradicting, connected, possible alias or unclear.
- existing knowledge is orientation and never evidence of the new source text,
- Inconsistencies, possible aliases and unclear comparisons remain necessarily manual,
- common neighbours and similar concepts do not create identity or technical edges,
- Reports, review files and terminal show the memory check intelligible,
- optional diagnostic mode `--no-memory-context`,
- Unchanged SQLite scheme and compatible 1.0 core protocols.

## 1.3.1 – Bounded review and progress display

- Second review only for deterministically prevalidated claims,
- technically blocked candidates are automatically rejected auditably,
- unknown relations remain directly manual,
- compact test responses in packages of not more than eight claims.
- limited output length for extraction and testing.
- automatic one-time repetition of invalid Ollama-JSON responses,
- automatic subdivision of individual sections of text to be published.
- dynamic claim limits for short model requests,
- continued review analysis with intermediate status per main section,
- Deterministic direction check for location, recommendation and purpose relations,
- a fixed direction for explicit sub-type formulations.
- Modality protection against safe edges from possible or conditional evidence,
- normalized but still true-to-word evidence orientation with a return to the exact original sentence,
- conservative division of unambiguous lists of terms into atomic candidates,
- more complete modality protection and secure transfer to matching `KANN_*` relations,
- Consistency protection for contradictory decisions and justifications of the second review.
- additional lexical barriers against false causality, proximity and chemical description,
- controlled standard relations for role, duration, correlation, basis, assignment, inverse influence, condition and contribution,
- precise separation of evidence for embossed/determined and serves as/deserved.
- Normalization of secure relations variants and technical barriers to catalog-related typing errors as well as non-canonical plural/infinitive predicates,
- Locks for vague concepts, lists, alternatives and embedded examples,
- importlocal duplicate recognition for conservative singular/plural variants without identity statement or merging nodes,
- visible sectional and test progress in the terminal.
- machine-readable and visible total operating time,
- real `qwen3:14b` comparison at the first section of `wissen.txt`.

## 1.3.0 – Local automatic preliminary review

- optional second Ollama pass to control the original text,
- automatic approval only with at least `0.98` review confidence, unchanged semantics and renewed deterministic rules.
- automatic rejection of clearly false or double candidates.
- semantic changes, contradictions, context and new relations remain manual,
- separately selectable extraction and test model.
- visible car decisions in the reusable review file,
- no automatic database change. The atomic review conclusion is retained.

Example

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --ollama-model qwen3.5:27b `
  --auto-review --review
```

## 1.2.1 – Faster reviews and weather comparison

- line-conscious distribution of long lists with smaller standard chunks,
- Source context and existing proposed relations in the review menu,
- Category filters, collection repulsion and auditable discarding.
- correct total and category numbers for review candidates,
- Placeholder protection for source name and independence keys,
- lexical review of relational meaning, negation and evidence anchoring,
- finer standard relationships for influence, measurement, research and description,
- real weather comparison with local Ollama instance and without database change.

Example

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

## 1.2.0 – Manual review before saving

- new terminal menu for checking each Analyzer candidate,
- Decisions `Erlauben`, `Bearbeiten`, `Zuordnen`, `Ablehnen` and `Später`.
- updated, versioned review files outside the knowledge database,
- additional global confirmation before approving a new type of relationship,
- Identity protection remains active even in manual processing,
- atomic commit for claims approved not more than 500.
- non-interactive JSON commands for scripts and integrations,
- Unchanged SQLite scheme and compatible 1.0 protocols.

Example

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
.\scripts\analyze.ps1 review
```

```text
[1] Allow  [2] Edit  [3] Reject  [4] Later  [Q] Quit
```

## 1.1.0 – NSS rebranding and hardened local Ollama analyzer

- public name **NSS – Neural Storage System** with compatible NeuroFS-Aliasesn,
- direct connection to a local Ollama-HTTP-API,
- automatic sectional analysis of complete `.txt` files,
- exact citations of evidence, atomic test barrier and context protection,
- controlled approval of new types of relations,
- mandatory source reliability for writing Ollama runs,
- selectable model, server address and time limit,
- additional protection against unintended claims of identity.
- Preview remains standard. Only `--commit` writes evidence records.

Example

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

```text
NSS ingestion preview: 3 claims Vorschau
```

## 1.0.0 – Stable Core

- explicit schema version and transactional migration,
- Database check, online backup and secured restore,
- atomic learning contract with preview and maximum 500 claims per batch,
- versioned analyzer, learning, response and context protocols,
- separate display of support and opposition.
- reproducible size, learning and retrieval benchmarks,
- fixed end-to-end release test,
- tested Windows and Linux runtime packages.

Example

```powershell
.\scripts\nss.ps1 database version
.\scripts\nss.ps1 database check --full
```

```text
schema_version=1 supported_schema_version=1
database check passed: mode=full schema=1 foreign_key_violations=0
```

## 0.9.2 – Live Activity Visualization

The 3D visualizer received the modes **Last request** and **Live**. Runtime tracks of `recall`, `activate`, `answer` and `context` remain separate from the expertise.

## 0.9.1 – Visualizer Controls

In addition, `Alle zeigen`, `Alle ausblenden`, targeted range selection, zoom to 25× and zoom to the point below the mouse pointer.

## 0.9 – Associative Activation

Introduction of budgeted activation with relation, direction, modality, confidence, evidence, depth and optional topicality as visible factors.

## 0.8.1 – Encoding Repair

Detection and controlled repair of older Windows 1252 data without automatic change of node identity.

## 0.8 – Concept Resolution and Hygiene

Unicode-capable name resolution, curated aliases, hygiene audits and safe node merges with preview.

## 0.7 – Relations and 3D Visualizer

Semantic relation catalog with canonical relations types and the first interactive 3D visualizer.

## 0.6 – Answer Layer

Sensible answers from existing nodes. Direct claims and indirect associations are separated.

## 0.5 – Text Ingestion

Conservative text analysis with preview. Only an explicit `--commit` takes claims together with origin as evidence.

## 0.4 – Local MCP Bridge

Local MCP interface as well as functions for monitoring and maintenance of the SQLite database.

## 0.3 – Evidence-based learning

Sources, information items and supporting or conflicting evidence became part of the data model.

## 0.2 – Multi-hop recall

Name normalization, `get-or-create` and Recall over several cycle-free paths with best score selection.

## 0.1 – Core

First C++17-/SQLite core with nodes, directed weighted edges, CLI and tests.
