# NSS 1.4.29 · Independent final audit and source checks

[Deutsch](release-1.4.29.md) · [Documentation](README.md)

NSS 1.4.29 adds an independent final audit to the Ollama workflow. After every candidate has a decision, the audit must pass before NSS can write the approved batch to `knowledge.db`.

If `--analyzer ollama --commit` finds claims, it too creates a review file, returns `review_required` (exit code 2) and leaves the knowledge database unchanged. The final audit still applies.

Current rules distinguish standard approval from approval backed by complete verbatim evidence. The sections below also document earlier test results. See [Confidence and quantity scope](#confidence-and-quantity-scope) for the applicable rules.

## New procedure

In the [5,000-word steel experiment](validation-steel-5000.en.md), the number of confirmed claims rose from 21 to 38 and then **50** after rule fixes, individual review, improved reference resolution and a successful final audit. Of those 50, 36 were confirmed again and 14 were new. Two earlier claims scored 0.94 and were deferred. Another 387 candidates were rejected or deferred with reasons. No item remained open and the thresholds stayed fixed. The test covered saving, repeating the import and multi-hop retrieval in an isolated database. The report lists remaining gaps in coverage and context.

The current audit uses `nss-quality-audit-de-v49`. It checks full sentence references, limits rechecks for misread lists and caches repeated extraction requests for coverage checks. Cached results still pass through validation. `KANN_ERSCHWEREN` expresses a possibility. `ERSCHWERT` asserts the effect.

The [wood experiment](validation-wood.en.md) tested lists of components, owners of properties, requirements tied to a purpose and possible material processes. NSS now distinguishes broad categories from individual instances. Automatic acceptance rose from 6 to 15 claims, with two pending. The [first full audit](validation-wood-final.en.md) added checks for storage, conditional changes, missing components and water relations. The recheck keeps the verified text and paragraph boundaries. Both local stages use resolved references. With extraction v54 and second review v76, 23 claims were accepted automatically at the same thresholds. Two manual decisions brought the selection to 25. Of these, 18 passed and seven remained open because of model confidence or conflicting interpretations. NSS blocked the import.

In the [16 December audit](validation-wood-audit-20261216.en.md) all seven original cases passed. Overall, 20 of 25 passed. Five other cases reopened and the import remains blocked. Neutral identifiers now hide earlier and expected verdicts. The model sees clearer candidate fields and shorter instructions. A narrow check covers complete category statements. The evidence and confidence thresholds remain unchanged. Identifiers in older tests could reveal the expected verdict, so those results were only partly blind.

The improvement after the stability measurement detects complete references to earlier terms within narrowly defined verifiable longer evidence. In addition, automatic preliminary review and final audit use the same control of missing process conditions. The review version at this stage was `nss-ollama-review-de-v70`. Old audit-approvals are not reused. [Examples and limits](qualified-claims.en.md#references-within-longer-excerpts).

The recovery of complete source statements is now also improving cases where the model proposed an unsupported claim. A full check uses the original file verified by checksum. `--pending-only` preserves its previous scope. New relations rules, explicit process conditions and narrowly defined owner resolutions will continue to be controlled by second review and audit. The audit now explicitly requires the review of German original terms without a meaningful translation. The confidence thresholds remain the same. [Examples and limits](qualified-claims.en.md#recover-supported-knowledge-after-an-incorrect-model-proposal).

NSS now resolves short chains of references across sentences while retaining the named process, property owner and process conditions. The second review and audit use the full original paragraph, a deterministic rendering of the references and the same relation definitions. Tests cover topic changes, paragraph boundaries, modality, ownership and the rule that a negative model verdict blocks approval. [Examples](qualified-claims.en.md#references-across-multiple-sentences).

After the normal interactive decision:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Example output

```text
Final audit <job-id>: 18 passed, 2 reopened
  Flagged by quality rules: 1
  Flagged by the local model: 1
  Flagged claims are pending again. Edit or reject them.
  Final audit time: 00:00:41.237 (41.237 seconds)
```

Only the two flagged claims are then open again. Already rejected candidates and the 18 inconspicuous approvals are not changed. After the correction or rejection, the same audit command is executed again.

In the interactive review NSS shows the reason, stable test codes and conservative repair instructions for a reopened candidate. For example, at `lost_condition` it is pointed out that the condition is explicitly obtained in the qualified concept or in a suitable relation. NSS does not perform this semantic correction independently.

If there are no more problems, the following will appear:

```text
Final audit <job-id>: 20 passed, 0 reopened
  Final audit passed. Atomic commit is available.
```

After that, the order can be saved:

```powershell
.\scripts\analyze.ps1 review commit <job-id> --source-reliability 0.85
```

## What the audit checks

The fixed rules already apply before automatic confirmation. A local model can thus not approve a known loss of meaning as “auto-bestätigt”. Repairable claims remain open. Before the last model call NSS checks the same rules again, even for manually edited claims. They recognize, among other things:

- lost conditions such as `bei 4 °C`,
- lost restrictions such as `überwiegend`, `nahezu` or `rund`.
- incomplete comparisons,
- a confusion of substance and molecule,
- a confusion of part and whole or state and place,
- misallocated grammatical roles and purposes.
- Owners in coordinated genitive lists, who become falsely subject themselves,
- lost numbers, approvals and property owners,
- Number ranges without measurement, about `Werte über 7` without indication of the scale,
- unsuitable, fluctuated or quantified node names,
- a valid claim that would be mistakenly stored as a classification.

Only candidates without such clear rule findings will then be tested independently against their exact evidence by the local Ollama model. The larger `source_context` may only resolve an explicit reference in the evidence. Restrictions or facts from neighboring sentences may not be incorporated into the claim. Prior knowledge from the NSS database is expressly not a supporting evidence.

Common model formulations are also more closely canonized: `GIBT_HIN_AUF` becomes `WEIST_HIN_AUF`, and a passive “wird als … verwendet” is stored as `DIENT_ALS` instead of active use. The subject must actually be the object used:

```text
Source: Wasser wird als Kühlmittel verwendet.
Result: Wasser --DIENT_ALS--> Kühlmittel

Source: Ingenieure haben Wasser als Kühlmittel verwendet.
No automatic result: Ingenieure --DIENT_ALS--> Kühlmittel

Source: Wasser wird als Kühlmedium oder Bestandteil von Produkten eingesetzt.
Result: Wasser --DIENT_ALS--> Bestandteil von Produkten

Source: Wasser ist Bestandteil von Produkten.
No automatic reinterpretation: Wasser --DIENT_ALS--> Bestandteil von Produkten
```

Explicit uses are thus also allowed in lists. A pure claim about the composition will not be used. In the case of numbers, the measure must be retained in the concept, for example `pH-Werte über 7`. NSS does not supplement a missing scale on suspicion.

## Protection against outdated approvals

The final audit is bound by its standard version and a hash of all semantic review decisions, including evidence actually used. If a claim or its evidence is changed afterwards, the previous approval is automatically invalid. Even an outdated audit version does not release a commit.

An incomplete or incorrect Ollama call does not change any decisions. The job remains unsaved and can be checked again later.

## Add supporting information

Before the local second review, NSS supplements closely limited, clearly stated in the same sentence. Example

```text
Source: Der Widerstand beträgt bei 20 °C etwa 12 Ohm.
Before: Widerstand --BETRAEGT--> 12 Ohm
After: Widerstand bei 20 °C --BETRAEGT--> etwa 12 Ohm

Source: Der Sensor erreicht bei 25 °C seine höchste Genauigkeit.
After: Sensor --ERREICHT--> höchste Genauigkeit bei 25 °C

Source: Der Antrieb erhöht die Drehzahl des Motors.
Before: Antrieb --ERHOEHT--> Drehzahl
After: Antrieb --ERHOEHT--> Drehzahl des Motors
```

The restriction remains in the measurement or property concept. The initial concept `Sensor` is not divided into several temperature-dependent sensors. The review shows each supplement before/after. In JSON it is in `source_repairs`. This information is an amendment protocol, not an approval. The normal supporting, relations and model tests as well as the final audit remain necessary.

NSS invents no units, converts no values and does not supplement any unclear measuring scale from prior knowledge. Unambiguated assignments, negations and modal formulations are not rewritten by these repair rules. In a strictly limited coordination such as `den Druck beziehungsweise die Energie des Wassers`, the common genitive reference can be bound to both simple property nouns. Already explicitly different owners are not unified.

For `Werte über 7`, the only specifically mentioned scale of the immediately preceding sentence can be supplemented, about `pH-Werte über 7`. Both coherent sentences become part of the supporting evidence. Without this source sentence, for several scales or over paragraph boundaries, the value specification remains open. The rule also works with other explicitly named `…-Wert` scales. It does not know any chemical limit values.

An explicitly bound passive use (`Kunststoff wird als Dämmstoff eingesetzt`) can use the already existing narrow approval threshold with positive model decision starting from `0.95`. This applies only after all other tests. The general threshold remains `0.98`. Active, negative or only possible uses do not receive this exception for claimed use. Explicitly possible uses are treated separately as `KANN_DIENEN_ALS` (see below). Model values are not measured error probabilities.

## Possible use, properties and quantity matching

Four general relations complement the catalogue:

| Relation | Meaning | Example |
| --- | --- | --- |
| `KANN_DIENEN_ALS` | Possible role, base `DIENT_ALS`, modality `possible` | Activated carbon → Filter |
| `BESITZT` | Explicitly named property | Steel → high strength |
| `REGULIERT` | Explicit rule effect | Thermostat → room temperature |
| `ENTSPRICHT` | Correspondence, symmetrical and non-transitive | One hour → 60 minutes |

`ENTSPRICHT` does not create identity and does not merge nodes. The automatic test requires specific quantities and units in the same evidence. It does not calculate any conversion. The other three relations are directed. Existing user-defined definitions are not replaced when the catalogue is completed. Contradictory relationship metadata prevent automatic confirmation.

```text
Source: Aktivkohle kann als Filter eingesetzt werden.
Candidate: Aktivkohle --KANN_DIENEN_ALS--> Filter
Modality: possible

Source: Wasser besitzt außerdem eine hohe Oberflächenspannung.
Before: Wasser --BESITZT--> Oberflächenspannung
After: Wasser --BESITZT--> hohe Oberflächenspannung

Source: Eine Förderhöhe von ungefähr 10 Metern entspricht grob einem Druck von einem Bar.
Before: Förderhöhe --ENTSPRICHT--> einem Druck von einem Bar
After: Förderhöhe von ungefähr 10 Metern --ENTSPRICHT--> grob einem Druck von einem Bar
```

If a simple possible use is missing completely in the first model response, a narrow pattern recognizes formulations such as “X kann als Y eingesetzt werden” directly in the source text. The completed candidate carries `extraction_method: literal_modal_usage` and then passes through the same rules, the local second review and the audit. Negation, conditional or otherwise bound sentences are not automatically rewritten by this pattern. “Das Material kann als Filter eingesetzt werden” now appears as a candidate, but remains open due to the unclear material.

The new literally bound patterns use the existing `0.95` threshold only after positive model decision and all other tests. Neither a high model number nor the change protocol replaces the source evidence. A different model decision remains. If the model at “X entsteht durch Y” reports a reversed causal direction, it is checked once with `Y --VERURSACHT--> X`. A continuing rejection is not automatically overruled.

## Review existing candidates

As long as a job does not contain any manual decisions, it can be re-examined without complete text extraction after updating:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Sample output (numbers and new ID depend on the job):

```text
Re-review <new-job-id>: 8 pending / 35 total
  New extractions: 0
  Existing review reused: no
```

The original order is retained. The new ID of the test prompt ensures that a check from an older test version is not reused as a current result. If you repeat the same check unchanged, its result will continue to be reused.

To be reworked only open candidates:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> --pending-only `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Sample output (no promised yield):

```text
Re-review <new-job-id>: 3 pending / 20 total
  New extractions: 0
  Previous decisions retained: 12
  Restored from original evidence: 2 candidates
  Review file: .../<new-job-id>.review.json
```

This mode also allows manually edited jobs. Existing decisions remain unchanged. Only open candidates return to the model. The original order is retained. If the selection of open candidates changes, an earlier check will not be reused. An old audit acroval is not taken over: before learning, the entire confirmed selection will be audited again. `--pending-only` is valid only for `review recheck`.

## Final coverage check

The summary recognizes source sentences which, after fixed signal words, could contain a relationship but do not occur in any previous candidate. Only these sentences are passed on to the local extraction model once more.

If a newly extracted candidate has the normal deterministic rules of proof and if he is not already on the job, NSS adds an open review point to him with the test code `coverage_gap`. It's never automatically accepted. If the follow-up run does not deliver a safe candidate, only a visible hint remains and NSS does not invent a replacement.

After the decision on new coverage candidates, the final audit must run again. Only when these claims are tested, the atomic commit is possible.

## Review of targeted post-processing

Local test on 29.11.2026 with `qwen3.5:9b`, on separate review files:

| Water review file | Before | After |
| --- | ---: | ---: |
| Provisionally confirmed | 14 | 24 |
| Rejected | 118 | 118 |
| Pending | 21 | 11 |

The `--pending-only` call took 95.236 seconds, received all 132 existing decisions unchanged and did not require any new extraction. Five candidates were added from the supporting evidence and five explicitly mentioned uses were additionally confirmed. The still open claims were not approved or saved.

A first technical control text with seven sentences provided four confirmed positive claims and two rejected candidates. The four claims also passed the independent final audit. Only possible use has not been recorded. The test therefore does not demonstrate full text coverage. Also this test knowledge was not saved. Ingestion and release end-to-end tests are successful.

### Post-processing of the eleven open claims on 29.11.2026

After completing the described rules, the same test review file was processed:

| Water review file | Before | After |
| --- | ---: | ---: |
| Provisionally confirmed | 24 | 30 |
| Rejected | 118 | 118 |
| Pending | 11 | 5 |

All 142 decisions already taken remained unchanged. The six further confirmations concern the litre correspondence, specific heat capacity, temperature regulation, cause of surface tension, high surface tension and the flow height correspondence obtained with approvals. They also passed the independent audit in an isolated review file with their literal source sections. This was not an approval of the entire water contract: its five open points and then the complete audit were required.

The two insufficiently modeled atomic numbers, the unspecified composition, values without a designated measuring scale and the incomplete reference of “Druck” remained open. Prior knowledge was not used to guess these gaps.

Seven candidates were identified in the re-technical check run: four confirmed, two rejected, one open. The possible use of the unnamed material is now visible. An additional control text with specifically named activated carbon and a thermostat confirmed both positive claims. The negative use of ceramics remained open for decision. The two positive claims went through separate audits. The thermostat claim passed. The possible use was reopened despite a positive verdict. The model score of `0.95` was below the audit threshold of `0.98` (`low_audit_confidence`). The detection of possible use is thus proven, a reliable automatic approval through all stages is not yet established. The audit threshold has not been lowered.

### Follow-up on 30.11.2026: five open claims and possible use

The targeted check took 23.752 seconds, no new extraction and received all 148 previous decisions unchanged:

| Water review file | Before | After |
| --- | ---: | ---: |
| Provisionally confirmed | 30 | 32 |
| Rejected | 118 | 118 |
| Pending | 5 | 3 |

In addition, there were `pH-Werte über 7 --WIRD_BEZEICHNET_ALS--> alkalisch beziehungsweise basisch` and `Pumpen --ERHOEHT--> Druck des Wassers`. Both subsequently passed a separate audit with complete literal evidence and targeted verification. The atomic numbers and the indeterminate composition remain open. In particular, the atomic data should be able to represent molecular reference and number separately from reusable material nodes. The composition lacks the clear owner, the strength of the dependence and the complete limitation of the rock layers. This information was neither guessed nor replaced by knowledge from the database.

The possible use of filters was also audited in the final control test: the first positive assessment was `0.95`, and the one-time independent review was `1.0`. The thermostat control passed without a recheck. The model must assess the proof of a possibility not whether the use actually takes place. Various test formulations also showed that model confidence scores fluctuate. The result is not a general guarantee of reliability.

The new check only applies to `pass` without error codes, confidence from `0.95` below the audit threshold and again proven literal binding. It is limited to possible roles and the described scales/owners' supplements. The second judgment must reach the unchanged threshold (by default `0.98`). A rejection, a concrete error message or a further lower value remains open. There is no repeat loop. Both answers are stored under `quality_audit.literal_recheck`. A `pass` with error codes is also no longer treated as an approval.

Ingestion regression tests also check ambiguous scales, separate owners, negations, conditions, fake repair metadata, negative duplicates and damaged audit responses. The release end-to-end test is also successful. All live runs used separate test review files. The original jobs and knowledge database were not changed. The entire water contract still requires a decision on its three open points and then a separate full audit. The individual tests do not replace this.

The complete new building and all tests were successful. After the last adjustment, the ingestion regression tests were successfully performed again. The live tests used `qwen3.5:9b` and separate review files. No test knowledge was written in the knowledge database. Individual test runs evidence continues to be neither complete text coverage nor general error-free.

## Compatibility

- SQLite Schema 2 complements claims qualifiers. Existing data are migrated transactionally.
- Existing professional claims and node names will not be changed during the upgrade.
- Manual reviews without Ollama can still be completed as before.
- `neurofs-learn/1` remains valid. Qualified plans require `nss-learn/2`.
- Older core versions cannot open Schema 2.
- Program version: `1.4.29`.
- Extract prompt: `nss-ollama-de-v41`. Review prompt: `nss-ollama-review-de-v56`.
- Final audit: `nss-quality-audit-de-v20`.

## Structured claim qualifiers

The follow-up is a molecule, atomic number and limited composition over `edges.qualifiers`. Quantities, strength and conditions remain in review, memory check, learning plan, merge, retrieval, response and visualization. [Examples and limits](qualified-claims.en.md) also explain the limited resolution of directly adjacent source sentences.

### Test environment of claim qualifiers (30 November 2026)

- Complete Windows Rebuild and entire test suite successfully, including 16 new tests for quantities, conditions, source resolution, review sharing, memory check, nodes merge, schema migration, rollback and restore.
- A separate precise control text delivered three confirmed qualified claims with `qwen3.5:9b`. Another candidate was rejected as a duplicate. Extraction and second review took 11.950 seconds.
- The independent final audit of the control text confirmed all three claims without reopening (3.803 seconds). The subsequent Core preview showed `committed=false`, three new edges and received claims qualifications.
- In the original water text, the composition claim was confirmed. The two molecular statements were rejected by the model because of the original subject “Wasser”. This rejection was not automatically overwritten.
- The additional full audit of the water review file (Auditprompt v9) tested 33 approvals: 22 passed, eleven reopened. In eight of these eleven cases the model score of 0.95 fell below the unchanged threshold of 0.98. The model raised semantic objections in three cases. The coverage check added two more open candidates. This separate review file had 13 open points. The following follow-up describes their editing and the new full audit with Auditprompt v11.

The real review files and the knowledge database have not been changed. The existing knowledge database was still checked as Schema 1. All experiments used separate review files or test databases. A successful control text proves no general error-freeness of the local AI.

### Follow-up: reopened claims and gaps in coverage

The examination now distinguishes the meaning of a catalogue relation from its literal name: `DIENT_ALS` describes a use as a role, not an identity. “Y entsteht durch X” establishes the direction `X --VERURSACHT--> Y`. A mere resemblance, another owner or a omitted condition is still not sufficient. The audit confidence assesses the text coverage, not the source reliability or the scientific certainty of an approval value.

Other limited source repairs will be provided with the following information:

```text
Bodenfeuchte --BEEINFLUSST--> Keimung
  qualifiers: {"degree":"strong"}
  Evidence: Die Bodenfeuchte hat einen großen Einfluss auf die Keimung.

Reibung --VERURSACHT--> hohe Temperatur
  qualifiers: {"condition":"In Lagern"}
  Evidence: In Lagern entsteht durch die Reibung eine hohe Temperatur.

Industrie --BENOETIGT--> enorme Wassermengen
  Evidence: Auch in der Industrie werden enorme Wassermengen benötigt.
```

A possible connection expressly introduced as a fist value retains `KANN_ERZEUGEN`, its approvals and `qualifiers.condition="Als Faustwert"`. An old `ERZEUGT` candidate from the limited “In … entsteht durch …” set form is depicted in a comprehensible way on `VERURSACHT`. The validity indication is retained. Each change is noted in `source_repairs` with the unchanged original evidence. Indeterminate extractions like `Wasser --BESITZT--> Eigenschaften` are not approved: The candidate does not call any concrete property.

The already existing one-off audit also applies to fully bound values with units/seats, structured claims qualifiers, explicit roles and clear causes of origin. It is only triggered in a positive judgment without error codes and a confidence from 0.95 below the approval threshold. Fixed source tests must also be carried out. Negative judgments or error codes do not trigger this follow-up run. There is no repetition to success and no automatic increase in confidence: the second finding must also meet the unchanged audit threshold 0.98.

If a model response explicitly withdraws its previous misdecision, this closely-recognized review is no longer regarded as a current warning. A mere withdrawal without a complete current justification is not enough. Current objections and mixed claims remain blocked. The full model text is retained in the review.

### Result of follow-up (30 November 2026)

On a separate copy only the 13 open points were checked again: twelve confirmed, the indefinite property statement rejected. The 142 previously decided entries remained unchanged. The two targeted recheck runs lasted 30.023 and 6.484 seconds. This was initially confirmed by 34 claims and rejected by 121.

The subsequent full audit took 79.273 seconds and resulted in:

| Result | Count | Meaning |
| --- | ---: | --- |
| Approvals without further objection | 27 | Existence of fixed rules and local final audit |
| Reopened | 7 | Positive model justification, but only 0.95 instead of the required 0.98 |
| New checkpoint | 1 | Mass of stored water. Quantity and context reference must be checked |
| Already rejected | 121 | Stay rejected |

Four of the seven reopenings concern explicitly mentioned roles of use. Her one-time review also remained at 0.95. Other cases concern body temperature, surface tension and their cause. No values have been raised or further repetitions have been started up to an approval.

The test review file `4ff71a6f0a2116c5b871` is less than `build/audit-followup-20261130/`. Its final position is **27 confirmed, 121 rejected, 8 open**. It is **Uncommittable**. The original review file stayed unchanged. The new repairs solve concrete loss of importance. The overall run continues to show a limit of local confidence assessment and an open source.

All 22 targeted qualifier tests passed, as did the ingestion, end-to-end release and packaging tests. Counterexamples check, among other things, false units, lost conditions, swapped directions, negations, deviating strength and contradictory model reasons. Knowledge database remained unchanged. No claims were learned.

### Confidence and quantity scope

The follow-up of the eight open points now separates the model evaluation from the approval reason. The model value remains unchanged. The general audit threshold remains `0.98`. A separate approval path applies to a small amount of fully recognized sentence forms: a positive, uncontested judgment from `0.95` onwards, no error codes and a completely recalculated source verification. This is an explicit extension of the approval rule against the previous status, no conversion from `0.95` to `0.98` and no measured probability of error.

The proof includes passive role lists, concrete properties, directly adjacent property causes and fully verified structured information. Deviating relationship properties, direction, quantities, conditions or negations block the approval. A model value below `0.95`, `review`, `reject` or a concrete objection is not sufficient. Also a value of `1.0` overwrites no contradictory reasoning. An explicit audit threshold above `0.98` disables this exception. [Commands and JSON protocol](cli-1.0.en.md#independent-final-audit-before-saving).

In addition, three issues of importance were clarified:

- `Wasser --REGULIERT--> Körpertemperatur` retains `condition="im Körper"`.
- The reference to “hohe Oberflächenspannung” retains the full property.
- The ten-ton figure of “das gespeicherte Wasser” is rejected as an incomplete candidate. The tank capacity does not occupy an actual level. The mass is not a general property of an indefinite amount of water.

The one-time review of a contradictory model decision now gets source and candidate without the previous incorrect answer. This answer remains understandable under `auto_review.previous_review`. In the waterfall, however, the causality assessment remained contradictory. Codex expressly confirmed this candidate as a manual decision after its own review of the original evidence. This is not counted as a fully automatic success and does not bypass the audit.

The new full audit with `qwen3.5:9b` took **58.277 seconds**:

```text
Final audit 4d8c4dd909544b7458c6: 33 passed, 1 reopened
  Approved after full evidence verification: 7 (positive model verdict at 0.95 or higher, score unchanged)
  Flagged by the local model: 1
  Coverage warnings without a reliable new candidate: 6
```

The final score is **33 confirmed, 122 rejected, 1 open**. The open point is the cause of the high surface tension: positive model foundation in terms of content, but `0.90`. The new rule does not release this value. The separate review file under `build/confidence-followup-20261130/` is therefore **Uncommittable**. The six coverage notes did not produce any further eligible candidates. This is not evidence of complete knowledge extraction.

All 30 targeted tests passed along with the full ingestion, end-to-end release and packaging tests. The new counterexamples also use other substances and topics and examine, among other things, false roles, modality, conditions, direction, quantity scope, contradictory justifications and an expressly stricter threshold.

Next test: a new, previously unused text of about 300–600 words from another topic. First, only analysis and review. It should contain some specific relationships, as well as at least one quantity indication or restriction. Test criteria are correct documentation, comprehensible reasons for approval and obtaining restrictions. The number of open points alone is not a quality measure. The water text remains a regression test with documented model limit. Original review files and knowledge database have not been changed.

### Testing transfer to a new topic with sand

The next unused text had 679 words and was analyzed unchanged in five sections with `qwen3.5:9b`, `--chunk-size 1600 --auto-review --review`. The memory check used a copy of the existing database. The product rules have not been adapted for this test.

First run, 127.279 seconds:

```text
Final review after merging: 5 accepted, 44 rejected, 4 pending
Memory comparison: 4 new, 2 linked to prior knowledge, 3 unklar
```

Three proposals were left open, `Wind/Wellen/Gletscher --BEWEGT--> Material`, and the characteristic of the fairly uniform graining of many desert sands. The five automatic confirmations are preliminary review results, no final audited approvals.

An additional separate diagnosis of these five confirmations challenged two statements of composition about deserts (`BESTEHT_AUS` to rocky areas or scree). The source speaks of several landscape forms and “vielen” landscapes. The proposed edges do not retain this scope. The model justified its objection partly with alleged exclusivity of `BESTEHT_AUS`. This reasoning is too rough itself: the relation does not automatically mean “besteht ausschließlich aus”. The extent and grammatical roles of the source remain decisive. The three other diagnostic judgments were positive at `0.95`, without approval due to the narrowly defined evidence rule. No full audit was performed because the original review still has open points.

Nine digits checked separately against the original text show both functioning barriers and loss of knowledge:

| Source content | Observation |
| --- | --- |
| Size range 0.063 to 2 millimeters | Interval extracted but blocked. Area and subject context must be maintained together |
| Possible blasting during freezing | Only the penetration of water into crevices has been retained |
| Sand is particularly common in quartz | Unqualified claim correctly blocked. Limited claim missing |
| Sand may contain feldspar or mica | Unconditional `ENTHAELT` blocked. Possible composition missing |
| Iron compounds can dye grains | No appropriate candidate |
| Plants slow down wind | Improperly bound proposed relation locked |
| Sand is used for concrete, mortar and roads | Descriptive use blocked because the reference “Er” to “Sand” is missing above the sentence limit |
| Not every desert sand is basically useless | No general inconsistency learned. The differentiated suitability also not covered |
| Extraction over natural supply | Incomplete possible consequences blocked. Comparison condition not shown |

In addition, the provisionally confirmed causal statement for weathering loses the word “viele” from “Viele Sandkörner …”. The automatic diagnosis did not object to this omission. A low number of open points is therefore not sufficient as proof of quality. Nor does a technical rejection mean that the original text contains a false claim.

Decision for the next development step: first stay with the sand text. Priority is given to the scope of quantity/frequency words and correct grammatical roles, followed by clear neighbouring reference numbers and size ranges. The protection rules are intended to depict restricted claims as completely as possible rather than merely discard them.

Review file and diagnosis are separated under `build/sand-validation-20261130/` (`76fe6292111d09a4ca9f.review.json` in subfolder `reviews`, as well as `accepted-diagnostic.json`, `source-checks.json` and `evaluation.json`). The original database remained the same byte. No nodes, edges or supporting evidence were added to the test copy either. Nothing was learned.

### Sand, grammatical scope, roles and references to use

The subsequent curing complements three claims: `frequency`, `subject_quantifier` and `object_quantifier`. “viele” and “besonders häufig” are therefore neither deleted nor additional term nodes. The reference follows the direction of the stored edge:

```text
Verwitterung von Gestein --VERURSACHT--> Sandkörner
  qualifiers: {"object_quantifier":"many"}
Sand --BESTEHT_AUS--> Quarz
  qualifiers: {"frequency":"particularly_often"}
Wüstensande --BESITZT--> recht gleichmäßige Körnung
  qualifiers: {"subject_quantifier":"many"}
```

The expressly mentioned size range retains `0,063`, `2`, `Millimetern` and `condition="In der Geologie"`. There will be no conversion, rounding or acceptance beyond enclosed limits. The range initially remains a concept with a literal number range, not a numerically questionable interval.

Limited neighbouring set samples combine an explicitly mentioned raw material, material or building material with “Er/Es wird … für … verwendet”. The original evidence including reference set remains visible. Ambiguity, sales change, negations and deviating modality do not comply with this rule. The rules do not use a list of certain substances. Counterexamples contain other topics.

The two inadmissible desert composition statements are now being rejected deterministically. Targets from another predicate or a foreign, explicitly assigned composition may not be taken over. An explicit list of components after a colon, however, remains permissible.

Reexamine the unchanged 53 candidates with review prompt v53, without new extraction and without learning, in **41.723 seconds**:

```text
Re-review 94d7397b681b322c8405: 3 pending / 53 total
  New extractions: 0
  Restored from original evidence: 9 candidates
Final result: 9 accepted, 41 rejected, 3 pending
```

The three open candidates remain `Wind/Wellen/Gletscher --BEWEGT--> Material`. Neither a new relation nor the indefinite object were automatically approved. The nine confirmations remain provisional.

A separate diagnosis of the nine confirmations with audit prompt v14 results in **eight individual tests passed**. At `Wasser --DRINGT_EIN_IN--> Spalten`, the model is positive with `0.95`. Without proper full source verification, this is not enough for the general threshold `0.98`. This point remains unexplained for the final audit. The review file was not altered by the diagnosis. A full audit and a learning commit were not performed.

The previous v13 diagnosis had wrongly rejected the use of roads as a role error. The relationship description now expressly clarifies that `WIRD_VERWENDET_FUER` also allows mentioned products and infrastructure as a purpose. A material function term is not required. The evidence must continue to explicitly mention the concrete use. No model value has been increased.

All 37 targeted qualifier tests passed, along with ingestion, Windows rebuild and test, release and packaging checks. After the last tightening of the grammatical role test, the 37 targeted tests, ingestion, release and package tests were successfully executed again. SQLite remains Schema 2. No further physical change is necessary. Qualified claims retain their own edges and evidence records while saving, merging and displaying.

The artifacts are under `build/sand-hardening-20261130/`: `94d7397b681b322c8405.review.json`, `accepted-diagnostic-final.json` and `deterministic-check.json`. The original database and its record numbers remain unchanged. The improvements are not yet proof of complete extraction: the remaining gaps in the first sand test remain. Next step remains the sandtext with the open movement relations and the remaining confidence case before another text expands the test series.

### Movement relation and final audit of the sand text

`BEWEGT` supplements the catalogue as directed, positive and non-transitive physical movement. `bewegen` is a grammatical variant of the same relation. The moving object is at the beginning, the moving object at the end:

```text
Source: Der Motor bewegt den Wagen.
Motor --BEWEGT--> Wagen
```

A list such as “Wind, Wellen und Gletscher bewegen Sand” binds the three output nodes to the same explicitly named target. However, the actual source says “Material”. The three candidates are therefore technically rejected without replacing “Material” with sand or rock fragments. This is not a claim that the source sentence is wrong: it does not provide a sufficiently specific subject for this learning path. Direction, negation, modality, conditions, self-movement and foreign predicates must not be lost.

An independent local control test with `qwen3.5:9b` found another limit: the model accepted not only engine/car and crank/plate but also “Musik bewegt Menschen” with `1.0`, although the catalog required physical movement. Therefore `BEWEGT` remains in the final review prompt v55 **Excluded from unattended inspection**. Notified candidates remain open for the human semantic test. Indefinite targets are already blocked. There is no exception for a high model verdict. The new check run confirms this lock for all three candidates. This is a documented limit, not a complete automatic solution of ambiguity.

For `DRINGT_EIN_IN`, on the other hand, there is a narrowly defined complete sentence level evidence. Example

```text
Wasser dringt in Spalten ein und kann beim Gefrieren das Gestein sprengen.
Wasser --DRINGT_EIN_IN--> Spalten
```

The first part of the statement is expressly asserted. The second act has its own possibility and condition. It is not saved as a safe consequence by this proof. A proof with negation, missing restriction, wrong direction or another sentence connection does not receive this proof. The unchanged complete evidence remains stored. A positive and consistent audit judgment from `0.95` on may be sufficient together with this proof. Negative judgments, error codes, lower model values and a stricter user threshold remain binding. The general threshold remains `0.98`.

The isolated sand review file `9df9e2f7ef2f1b161ebc` was created with Review v54 and Audit v15, even before the additional v55 barrier for designated motion targets. This later ban does not affect any of its nine confirmed candidates. The three undetermined goals of movement were already technically rejected. The re-review lasted **41.348 seconds** and delivered 9 confirmations, 44 rejections and 0 open points without new extraction. Then the complete final audit of this sand review file was executed for the first time, in **18.096 seconds**:

```text
Final audit 9df9e2f7ef2f1b161ebc: 7 passed, 2 reopened
  Flagged by the local model: 2
  Please edit or reject the pending audit items.
Final result: 7 accepted, 44 rejected, 2 pending
```

The penetration claim consisted of Model Confidence `1.0`. The additional `0.95` documentation route was not required in this live run. Two other claims were opened by the model because of incorrect descriptions of the candidates:

- `Verwitterung von Gestein --VERURSACHT--> Sandkörner`, with `object_quantifier=many`: The audit claims a reversed direction, although the candidate has the right direction described by the model itself.
- `Wüstensande --BESITZT--> recht gleichmäßige Körnung`, with `subject_quantifier=many`: The audit claims that the quantity indication is in the node names. In fact, it is already separated in `qualifiers`.

These negative model verdicts have not been overruled or replaced by repeats up to approval. The review file is **Uncommittable**. The next test points are the reliable interpretation of the candidate structure and the consistency of such audit justifications. First, the same sand text remains active. Zero open points before the audit are not proof of quality. Even the lack of coverage information from this audit does not prove complete extraction.

The complete Windows new build includes C++, MCP, Ingestion, Retrieval, Migration, Visualizer, Release and Package tests. After the last movement lock, all 42 targeted tests and the ingestion tests are again available. Counterexamples include other substances, technical movement, wrong direction, possibility, conditions and explicitly positive model misjudgments.

Artifacts: `build/sand-motion-20261130/9df9e2f7ef2f1b161ebc.review.json`, `motion-smoke.json` (found before the lock), `motion-smoke-v55.json` (control after) and `integrity-check.json`. The real knowledge data remains unchanged. Neither original nor test copy have received new nodes, edges or supporting evidence.

### Audit consistency in direction and quantities

On 1 December 2026 the two reopened sand claims were specifically processed. The error was in the model interpretation of the candidate fields: the direction was already correct, and `subject_quantifier=many` reached the auditor as a separate claim qualifier. The reasons described these fields nevertheless differently than actually passed.

The final audit v20 complements exactly an independent review of a closely identified structural contradiction. Prerequisites are an unchanged claim, a complete literal sentence level evidence including all characteristics, appropriate objections and all normal protective tests. The following are supported:

- Objection of a reversed direction with proven directed claim.
- Objection of a quantity in the node names, although it is stored separately.
- Objection of a missing quantity, although exactly the mentioned quantity field including source evidence is present. A missing or incorrect quantity does not meet the rule.

Other objections, such as lack of conditions, preclude this path. Likewise, incorrect endpoints, lost property words, deviating modality, conflicting relationship metadata and unsupported excerpts remain blocked.

The individual test receives a compact presentation and complete proof:

```json
{
  "source_node_name": "Wüstensande",
  "edge": {"relation": "BESITZT", "qualifiers": {"subject_quantifier": "many"}},
  "target_node_name": "recht gleichmäßige Körnung"
}
```

This view is formed mechanically from the existing fields. It does not contain any new claim. The previous model response, repair history and larger neighboring set sections are not sent along. The test instruction distinguishes graph roles from grammatical roles and an independent partial statement from other predicates of the same sentence. A short full justification is necessary. German contradictory justifications also prevent a positive approval.

Rejection, uncertainty, faulty output or a connection error remain open. After this attempt, there is no attached further semantic review in the same audit. A positive second judgment must comply with the previous clearance rules. The general threshold `0.98`, the narrowly defined full source verification starting from `0.95` and higher user thresholds remain. Both model values are logged unchanged.

Development tests with the stored misjudgments initially showed further misunderstandings and an incomplete model explanation. These intermediate events remain as diagnostic artefacts. The compact display with a complete short explanation solved both original cases in the isolated control run. The subsequent full audit showed further notification variants of the same overlooked quantity indication. Therefore, the final detection also checks the contradiction between the alleged missing quantity and the existing, fully documented quantity field. This is a change in the test rule between development runs. Within a product audit, it remains at most one semantic additional test per claim.

The outstanding points were examined at `review recheck --pending-only` and the remaining decisions were retained. There was no new text extraction. The final review lasted **2.670 seconds**, the full audit **15.184 seconds**:

```text
Final audit 342dd154559b9e77172c: 9 passed, 0 reopened
  Approved after full evidence verification: 3 (positive model verdict at 0.95 or higher, score unchanged)
  Candidate structure independently rechecked: 1 (at most once per claim)
  Final audit passed. Atomic commit is available.
Final result: 9 accepted, 44 rejected, 0 pending
```

In the actual total run, the model contested the desert sand quantity specification with confidence `1.0`. The independent individual review assessed the full claim positively with `0.95`. Together with the complete source verification, it complied with the existing rules. The original objection and the second judgment are under `quality_audit.structure_recheck`. The causal claim passed the first audit step.

The review file is approved against Audit v20. **No learning commit was executed** The real knowledge database and the test copy still have 1202 nodes, 919 edges and 931 evidence. The real file remained the same byte. The original review file was not changed either.

All 49 targeted tests and the complete ingestion tests pass. The controls include real directional errors, missing or misallocated quantities, missing conditions, other topics, re-rejections, API errors, incomplete responses, higher thresholds and the prohibition of chained inspections. Release and package tests were also successfully executed. The C++ core remained unchanged in this step.

The artifacts are under `build/sand-audit-consistency-20261201/`: `342dd154559b9e77172c.review.json`, the `recorded-objection-replay*.json` diagnostics, intermediate review files and `integrity-check.json`. These review files belong to the isolated test directory, not to the normal ingestion directory.

The two concrete audit problems are thus solved in the regular course of events. Now a new, short text from another topic makes sense. The nine approvals prove neither complete extraction of the sandtext nor general reliability of the local model. The movement relationship remains open for the previously documented reason for human semantic testing.

### Transfer test with a new ice text

On 3 December 2026 a new text with 672 words was tested on a separate database copy. The program status remained unchanged: Extraction v41, Review v56, Audit v20. Local model `qwen3.5:9b`, section size 1600 characters. The test does not contain any adaptation of the rules to the ice text and no learning commit.

The call corresponds to the normal learning process, with its own test directory for database, review files and activity files:

```powershell
.\scripts\analyze.ps1 file <Eistext-Datei> --analyzer ollama --ollama-model qwen3.5:9b --ollama-timeout 900 --chunk-size 1600 --auto-review --review
```

```text
Chunks: 5
Final review: 6 accepted, 27 rejected, 4 pending
Duplicate candidates merged: 8
Coverage check: 2 source sentences in 1 targeted follow-up run
Memory comparison: 8 new, 3 linked to prior knowledge
Total runtime: 00:01:37.449 (97.449 seconds)
```

The counters describe candidates and model decisions, no measured completeness or technical truth rate. In particular, rejected candidates should not be equated with false claims in the original text.

For example, the formation of sea ice by freezing sea water, the influence of ice areas on the climate and the contribution of melting land ice to sea level rise were mapped. The known nodes `Wasser` (24), `Meereis` (822) and `Klima` (732) were detected during the comparison. The water candidate was subsequently rejected because of the false subspecies relation.

The four open candidates present different problems of presentation:

| Candidate | Missing or unexplained information |
| --- | --- |
| Freshwater — BESITZT → Density | The maximum and condition “bei ungefähr vier Grad Celsius” are missing. |
| Many small bubbles — STREUT → Light | Quantity indication is in the node names. Binding to coordinated subjects must be maintained. |
| Icebergs — BESTEHT_AUS → Freshwater ice | “überwiegend” was not presented as a restriction. |
| Already floating sea ice — VERAENDERT_KAUM → Sea level | New proposed relation. “beim Schmelzen” and “kaum unmittelbar” are not yet shown cleanly. |

The full audit is not permitted with open candidates. Therefore, only the already confirmed subset was diagnosed separately and without modification of the review file. The model rated all six references positive with `0.95` each. No claim fulfilled the existing general audit threshold `0.98` or the narrower full source verification during this run. **The subset diagnosis is not a pass full audit and no learning approval** It took 7.418 seconds.

The manual countercheck also shows reasons not to simply lower the threshold: At “Schnee streut Licht” the subject referred to in the evidence “seine vielen Kristallflächen” was extended to the whole. In the case of dark seawater, the comparative claim “mehr Strahlungsenergie” was lost. For “Risse”, the scope of “viele kleine Luftblasen und Risse” must also be clarified. The positive model verdicts does not solve these questions.

Important information is also lacking in the confirmed subset: ice as a solid form of water, the freezing point under normal air pressure, the approximate volume increase by nine percent and the heat absorption during melting. This has several causes: wrong candidates, lack of structured conditions and too tight validation rules. For example, “dunkler Boden” is mistakenly treated as a separate part of a list, although the word group has its own main word. “Schmelzendes Eis nimmt Wärme auf” is rejected because of the rewording of evidence “Beim Schmelzen nimmt Eis Wärme ... auf”. These are concrete starting points for general improvements, not reasons for a general approval.

An additional problem concerns the already stored memory: In case of two light candidates, the comparison fails on an older relation name with invalid UTF-8 bytes. A write-protected review of the test copy found 104 affected edges with 58 different relation names. The tested node names are valid UTF-8. The output `8 neu` also contains candidates without a successful comparison and must therefore not be read as eight proven new claims. The data were only examined, not repaired or recoded.

The next work should first secure the memory check and its message in case of read errors. After that, general rules for property carriers, conditions, comparisons and quantities are followed in enumerations. The ice text remains unchanged as a comparison case. A new text is not necessary for this.

Artifacts: `build/ice-validation-20261203/`, in particular `reviews/fba6eced1d0db715e1b5.review.json`, `accepted-subset-diagnostic.json`, `encoding-findings.json`, `baseline.json` and `integrity-check.json`. Source text-SHA256: `f1b5661196e129ed80c2e2cd1983ff4066e06c2256afe67379997663b1868ac4`. The real knowledge database remained byte the same. Original and test copy still have 1202 nodes, 919 edges and 931 evidence. The original review file also remained unchanged due to the additional diagnosis. There was no change in the program code,

### Restore memory comparison for older umlaut encodings

The subsequent step on 3 December 2026 fixes the reading error from the ice test. Relation names are read as bytes during comparison. Valid UTF-8 remains unchanged. There is limited compatibility for individual older Windows bytes of `ÄÖÜäöüß`. Affected edges are in `encoding_warnings` and are reported in the progress report. Unknown damaged bytes are not replaced and edges are not left out quietly. Your query remains explicitly `unavailable`.

The entire comparison remains write-protected. Compatibility does not alter the edge identity or the relation meaning and does not create aliases or additional evidence. An exact comparison is not extended to similar written relation names. This is a repair of the reading path, not a description of the historical database.

The memory format is now `nss-memory-context/2`, the second test prompt v57. `unavailable` and `disabled` are separate states. A model can no longer overwrite a failed match with an alleged novelty or confirmation. The counters and interactive display of old reviews also detect the stored failure. The check against the source text and the previous approval thresholds remain unchanged. The new version identifiers prevent the use of the old comparison as a current test result.

Check on all 11 previously matched ice candidates on a database copy:

```text
Read errors before: 2
Read errors after: 0
All 104 affected legacy relation values read successfully.
Risse / Licht: linked to prior knowledge, existing node Licht = 4
Viele kleine Luftblasen / Licht: linked to prior knowledge, existing node Licht = 4
```

A regular re-review of the same saved candidate with `qwen3.5:9b` confirms the working match without new extraction:

```text
Re-Review 3/5: memory comparison (0 exact matches, 3 with related knowledge)
Re-Review 3/5: accounted for legacy encoding on 1 stored edges while reading
Re-review 822cfab60f592a19ab3a: 3 pending / 37 total
New extractions: 0
Final result: 4 accepted, 30 rejected, 3 pending
Memory comparison: 6 new, 5 linked to prior knowledge, 0 unavailable
Re-review time: 00:00:40.908 (40.908 seconds)
```

The change in the content model verdicts is not proof of higher extraction quality. In particular, rejecting individual air bubbles or. Cracks due to their enumeration remain subject to technical examination. The density condition, the predominant composition and the limited sea level effect remain open. Even the lost comparison with dark seawater has not yet been fixed. Therefore, no full audit or learning commit was carried out.

The 56 targeted tests and the complete ingestion suite passed. The new regression tests check valid UTF-8, mixed encoding, limited Windows characters, unknown damage, locked/missing/incomplete databases, unchanged stored bytes, model misclassifications as well as counters and display of old review files. The C++ core remained unchanged.

Artifacts: `build/ice-memory-20261203/memory-comparison.json`, `reviews/822cfab60f592a19ab3a.review.json` and `integrity-check.json`. The real knowledge database, the original ice text and the initial checklist remain unchanged.

### Conditions, shares and scope of effect in the ice text

The next step on 3 December 2026 illustrates the three open limitations structured. Example of the claims:

```text
Süßwasser --BESITZT--> größte Dichte
  condition: bereits vor dem Gefrieren; bei ungefähr vier Grad Celsius
Eisberge --BESTEHT_AUS--> Süßwassereis
  proportion: predominantly
Bereits schwimmendes Meereis --VERAENDERT--> Meeresspiegel
  condition: beim Schmelzen; degree: barely; effect_scope: direct
```

A majority is no frequency and no invented percentage. “Kaum unmittelbar” means neither “gar nicht” nor a claim for all indirect effects. The new relation `VERAENDERT` is directed and not transitive. `VERAENDERT_KAUM` is only disassembled with appropriate source evidence, not introduced as a general alias. Schema 2 and `nss-learn/2` remain unchanged. The core and display in the visualizer have been expanded accordingly.

The limited source check also receives volume evidence records at scattering: “Viele kleine Luftblasen” becomes `kleine Luftblasen` with `subject_quantifier=many`. The reference of the same quantity to the following cracks remains unclear. From scattering crystal surfaces no unconditional claim is made over their entire owner. Images of “mehr Strahlungsenergie” remain blocked without correctly illustrated comparison.

A first fresh test after these changes left out the maximum density. Therefore NSS now complements overlooked, fully verifiable qualified claims based on narrow sentence patterns as `literal_qualified_source`. The wrong model output is retained separately. The supplement requires the usual second review and the final audit. Approval thresholds have not been lowered. There is no additional extraction call. The samples are also tested with material properties, components, salt and particles and do not allow general resolution of any pronouns or genitive forms.

A storage and retrieval test also revealed different name keys between Python and Core. The memory check now uses the same ASCII/Umlautnormalization as the core. `SÜẞWASSER` finds `Süßwasser`, while `Maße` and `Masse` as well as full-width and ASCII characters remain separate. No database names are rewritten or aliases created.

Measurements with `qwen3.5:9b`, five sections and an isolated database copy:

| Checks | Accepted | Rejected | Pending | Runtime |
| --- | ---: | ---: | ---: | ---: |
| Review existing 37 candidates without extraction | 7 | 30 | 0 | 27.862 s |
| Full final audit of these seven claims | 7 passed | 0 reset | 0 | 13.259 s |
| First fresh run before addition of overlooked claims | 5 | 33 | 0 | 69.001 s |
| Final fresh run with supplement | 6 | 32 | 1 | 78.503 s |

The final fresh run contains all three claims shown above. His new open candidate is `Salzwasser --VERAENDERT--> Gefrierpunkt`. The source, on the other hand, identifies dissolved substances as a possible cause of change and then describes the lower freezing temperature of salt water. The model verdict names the wrong causer, but breaks off in its explanation. NSS therefore keeps the candidate open for examination. No full audit was performed for this new review file. The passed audit of the earlier list applies exclusively to their seven claims.

The results evidence did not complete text coverage. In particular, a cover note for “Eis entsteht nicht nur durch das Gefrieren einer Wasserfläche” remained during the audit of the older list without any reliably supplementable claim. Comparisons that are not yet visible will continue to be blocked.

Current identifiers: Extraction `nss-ollama-de-v43`, second review `nss-ollama-review-de-v59`, Audit `nss-quality-audit-de-v21`. The first re-review and the first fresh run still used v42/v58. The final fresh run used v43/v59. The memory format remains `nss-memory-context/2`.

68 specific tests. The full build/test suite including Core, Ingestion, MCP, answers, activation, database management, learning batches, benchmarks, release end-to-end, package, migration and visualizer also exists. After a final limitation of the sentence patterns, all 68 targeted tests were successfully performed again. The tests also check qualifier identity, rollback for invalid combinations, recall, response display and exact memory hits after saving in temporary databases.

Artifacts under `build/ice-qualifiers-20261203/`:

- `reviews/349bf41266ac360c2a7f.review.json`: recheck with passed audit.
- `reviews/96386de919c1cb070c42.review.json`: first fresh run.
- `reviews/d78a60efb8e93b32af65.review.json`: final fresh run.
- `integrity-check.json`: unaltered original database, test copy, source and initial checklist. Each 1202 nodes, 919 edges and 931 supporting evidence in the databases.

These review files are located in the isolated test directory, not in the normal Ingestion folder. Nothing has been taken over into the live database.

### Incorrect attribution of the freezing point

The follow-up on 3 December 2026 closes the open candidate `Salzwasser --VERAENDERT--> Gefrierpunkt`. In the example, “verändern” belongs to “gelöste Stoffe”. Salt water has the verb “gefriert” in the following sentence. A limited review of active change sentences now detects this incorrect assignment before another AI call. It also works with the automatic review and in the final audit. Also with the correct causer an explicit “kann/können” must not become a certain fact.

The test does not depend on words such as salt water or freezing point. Tests with pressure, components, temperature, conductivity and frequency check the same limit. Complex or unrecognized sentence forms are not newly approved. The previous tests remain responsible. There is no automatic replacement of the causer and no guessed resolution of “diesen Wert”. Core, database schema and relation catalog remain unchanged.

In an isolated copy, only the open point was re-examined:

```text
Re-review c31558185da921732f31: 0 pending / 39 total
New extractions: 0
Previous decisions retained: 38
Re-review time: 00:00:00.045 (0.045 seconds)
```

Interim update: 6 confirmed, 33 rejected, 0 open. The rejection bears `model=nss-deterministic` and the reason that the subject does not belong to the expressly mentioned verb of change. The six confirmed claims were then regularly audited with `qwen3.5:9b`:

```text
Final audit: 4 passed, 2 reopened
Coverage warnings without a reliable new candidate: 1
Final audit time: 00:00:19.239 (19.239 seconds)
```

The two reopened claims are `Gefrieren von Meerwasser --VERURSACHT--> Meereis` and `Eisflächen der Erde --BEEINFLUSST--> Klima`. The model describes both as explicitly proven, but only awards 0.95 instead of the required 0.98. They remain open with `low_audit_confidence`. The final score is therefore **4 confirmed, 33 rejected, 2 open**. There is no learning approval for the entire review file. The threshold was not lowered and the audit was not repeated in the hope of other model values alone. The well-known cover indication for the non-exclusive formation from a water surface also remains without safely supplementable candidates.

The 72 targeted tests and the complete ingestion suite passed. A first limited recovery test was successfully repeated with the required local rights. The first audit attempt could not reach the local Ollama port due to lack of socket rights. It did not change review decisions. The audit evaluated above then successfully went through with local access to the professional decision.

Extraction v44, second review v60 and Audit v22 prevent old results from being reused as current test. There are no new CLI switches. Artifacts are less than `build/ice-actor-20261203/`, in particular `reviews/c31558185da921732f31.review.json` and `integrity-check.json`. Original source, initial checklist and real knowledge database remain unchanged. Nothing learned,

### Verify complete formation and influence clauses

The two remaining confidence cases were examined on 3 December 2026. Both already passed all normal source and meaning tests. The model returned a positive verdict of 0.95. These patterns lacked the complete source verification required for the special audit path.

The existing route receives two limited, non-territorial sentence patterns:

```text
Source: Meereis entsteht hingegen durch das Gefrieren von Meerwasser.
Gefrieren von Meerwasser --VERURSACHT--> Meereis
Rule: explicit_formation_clause

Source: Die Eisflächen der Erde beeinflussen das Klima.
Eisflächen der Erde --BEEINFLUSST--> Klima
Rule: explicit_influence_clause
```

The entire claim must fit, including full event and owner details. `Meerwasser` replaced not `Gefrieren von Meerwasser`. `Erde` did not replace `Eisflächen der Erde`. The tests test friction, corrosion, pressure and the speed of an engine. Negations, modality, conditions, quantities, swapped roles, remote owners and additional sentences do not receive this proof. Neighbouring context does not replace any missing evidence. Denial or contradictory model verdicts remain binding.

The general limit remains 0.98. The existing special path requires at least 0.95, a positive, non-conformity model thickened and the complete source verification including all normal tests. A higher user setting will continue to turn it off. Model values are neither increased nor displayed as measured hit probability. The review file logs `acceptance_basis=literal_witness`, rule, original quotation and unchanged model verdict. There are no additional model calls for this.

The two open candidates were regularly re-examined with `review recheck --pending-only` in an isolated copy. The 37 other decisions were retained. After that, all six adopted claims were audited once with `qwen3.5:9b`:

```text
Re-review b5aea8eb37726ee060d9: 0 pending / 39 total
New extractions: 0
Re-review time: 00:00:12.235 (12.235 seconds)

Final audit b5aea8eb37726ee060d9: 6 passed, 0 reopened
Approved after full evidence check: 6
Coverage warnings without a reliable new candidate: 1
Final audit time: 00:00:12.664 (12.664 seconds)
```

Final score: **6 confirmed, 33 rejected, 0 open. Final audit passed**. All six model values remain at 0.95. The two new sentence references and the four existing proofs for structured information are each logged. The incorrect allocation of salt water to freezing point is automatically rejected. The unchanged cover note for “Eis entsteht nicht nur durch das Gefrieren einer Wasserfläche” still did not reveal any reliably complementary claims. The passed audit therefore confirms the audited claims, not a complete record of the entire text.

The 76 targeted tests and the complete ingestion suite passed. A test of the entire audit run checks the stored evidence rules, unchanged model values, missing repeat calls and the continued lock of false originators. Core, schema, relation catalog and normal extraction remain unchanged. The audit identifier is now `nss-quality-audit-de-v23`. Extraction v44 and second review v60 remain.

Artifacts: `build/ice-audit-20261203/reviews/b5aea8eb37726ee060d9.review.json` and `build/ice-audit-20261203/integrity-check.json`. This review file is only in the test directory. Real database, test database, source text and initial checklist are unchanged. The databases still contain 1202 nodes, 919 edges and 931 evidence. The test stored no knowledge.

### New topic · Fishing

On 3 December 2026 a test text about fishing with 705 words and 5051 characters was checked. The run used `qwen3.5:9b`, section size 1600, auto review and a freshly read-only copy of the existing memory. Program code, limit values and prompt versions have not been changed for this comparison.

```text
Chunks: 4
Final review: 9 accepted, 36 rejected, 3 pending
Coverage check: 5 source sentences in 3 targeted follow-up runs
Memory comparison: 11 new, 1 linked to prior knowledge
Total runtime: 00:01:42.232 (102.232 seconds)
```

The new theme shows two loss of importance, which already affects automatically confirmed candidates:

| Original evidence | Produced claims | Problem |
| --- | --- | --- |
| Artificial baits are made of rubber, metal **or** plastic. | Three single `BESTEHT_AUS`-edges without limitation | Material alternatives have been disassembled into three unrestricted compositions. |
| Fish are hot animals. **Your activity** is influenced by water temperature and oxygen. | `Fische --WIRD_BEEINFLUSST_VON--> Wassertemperatur` | The affected property was replaced by its owner. |

Four of the nine automatically confirmed claims therefore require a correction before learning. The first model examiner justified the change from activity to fish with a supposed NSS modeling convention. There is no approval rule for that. His reasoning also ended incompletely. The open oxygen candidate contains the same loss of property.

A regular final audit is blocked at three open points. For diagnosis, only the nine confirmed candidates were examined separately with the current audit prompt against their evidence, without altering repeat paths and without review decisions. That took 11.405 seconds. The model rated all nine positive. Eight met the first automatic audit threshold. In particular, all four claims contested above received 1.0, and the previous fixed audit rules found no objection there. A higher limit does not therefore remedy these loss of meaning. This diagnosis is **no passed full audit and no learning approval**.

The three open points are:

- `Fische --WIRD_BEEINFLUSST_VON--> Sauerstoff`: In addition to the wrong property assignment, two existing oxygen nodes are dissolvable, `8 [substance]` and `809 [concept]`. The ambiguity was correctly blocked. Nothing was merged.
- `Viele Arten --SUCHT_AUF--> kühlere Bereiche`: new proposed relation, unselfish subject name and condition to be preserved “bei Hitze”.
- `Hechte --SPEZIALISIERT_AUF--> schnelle Beutezüge`: new proposed relation that remains unconfirmed.

Other false candidates were reliably intercepted, about `Angler --BEEINFLUSST--> Wetter` from a sentence about evaluating the weather or `Biss --KANN_ERZEUGEN--> Verletzung` without injury in the evidence. The 36 rejections are nevertheless not 36 false source statements: Among them are usable contents with inappropriate relation names or node names, such as the classification of fishing as a form of fishing and claims for equipment.

Next priority is the general protection of alternatives in compositions as well as the separation between influenced property and owner. For this, the same fishing text remains as regression test. The errors must not be concealed by flat-rate relaxation of the rules.

Artifacts under `build/fishing-validation-20261203/`: `source.txt`, `analysis.log`, `reviews/053db63a71173ecf78bd.review.json`, `diagnostic-audit.json`, `source-checks.json`, `assessment.json` and `integrity-check.json`. The source check only uses the provided text, no external technical or legal confirmation of its contents. Real database, test copy and source file remain unchanged. Nothing learned,

## Follow-up: Material alternatives and influenced properties

The two meaning losses found in the Angeltext are now secured in preliminary review, automatic approval and audit. “Gummi, Metall oder Kunststoff” does not become three unrestricted components. This valid source information remains unmodeled as an alternative. The lock does not mean that the original sentence is wrong. “Und” lists and alternatives in independent sentences are not blocked at all.

With a clearly documented reference NSS “Ihre Aktivität” can supplement to “Aktivität der Fische”. The complete two-sentence-level evidence and the change remain logged. Active and passive candidates are verifiable:

```text
Wassertemperatur --BEEINFLUSST--> Aktivität der Fische
Aktivität der Fische --WIRD_BEEINFLUSST_VON--> Wassertemperatur
```

This creates neither an identity with fish nor automatically both edges. The proof is only valid for the documented, unambiguous sentence form. Change of paragraph, ambiguous owners, negation and alternative factors are not guessed. A positive model verdict and the existing tests remain necessary. Old approvals with lost property reference are locked in the audit regardless of a high model value. Details and other examples are listed under [Qualified claims](qualified-claims.en.md#alternative-materials-and-affected-properties).

All model runs used `qwen3.5:9b` and an isolated copy of memory:

| Run | Accepted | Rejected | Pending | Time |
| --- | ---: | ---: | ---: | ---: |
| Existing 48 candidates re-examined, interim report v45/v61 | 6 | 39 | 3 | 45.886 s |
| Fresh extraction with intermediate level v45/v61 | 5 | 42 | 4 | 133.544 s |
| These 51 candidates with final review prompt v62 re-examined | 8 | 40 | 3 | 27.521 s |

The fresh extraction actively formulated the influence. This made it noticeable that at first only the passive form received the complete source verification. The addition for both directions is confirmed by the last run. It did not perform any further extraction. The current combination is Extraction `nss-ollama-de-v46`, Review `nss-ollama-review-de-v62`, Audit `nss-quality-audit-de-v25`. The fresh extraction itself was still running at v45.

The final review file is `0f7878cd449b17a626cc`. Stay open:

- `Sauerstoff --BEEINFLUSST--> Aktivität der Fische`: complete reference, but still two existing oxygen nodes (`8 [substance]`, `809 [concept]`). No automatic selection or merge.
- `Köder --LIEGT_NAHE_BEI--> Boden`: new proposed relation. In addition, “beim Grundangeln” and “am oder nahe dem Boden” must be fully taken into account.
- `Naturnahe Gewässer --LEISTET_DIENSTE_FUER--> Umwelt`: new proposed relation.

The eight confirmations are not yet a learning approval. Among them are two shortened claims for fly fishing: the source data “leichte künstliche Fliegen” and “spezielle Schnur” are not fully preserved in the target nodes. This is another checkpoint for the next follow-up. A full audit was not carried out due to the open points. We therefore stick to the fishing text before a further change of topic makes sense.

Validation: **85 Targeted tests passed**, complete ingestion tests passed. The new tests contain other subject areas, valid counterexamples, wrong directions, ambiguous references, inventory node resolution as well as audit and memory limits. The additional final direction check was also checked against the final review file without further model call. The core and the schema were not changed for this follow-up.

Artifacts under `build/fishing-scope-20261203/`: `baseline.json`, `recheck.log`, `fresh-analysis.log`, `final-recheck.log`, separate `reviews/`, test protocols and `integrity-check.json`. The original database, source code and previous review files remain unchanged. Nothing learned,

## Follow-up: Three open fishing points and complete equipment

The two abbreviated objects of use are supplemented from the unique word group in the original sentence: `leichte künstliche Fliegen` and `spezielle Schnur`. Evidence and addition remain comprehensible. The same rule is tested with other subject areas, such as a laboratory with sterile instruments. It does not recommend any selection at “feine Filter und grobe Filter”, does not preserve the existing grammar tests and combines described objects with their general terms. The special full audit test is `complete_used_object`. No model values are increased or limit values are lowered.

The three previously open points are edited in the isolated test review file:

| Candidate | Decision and border |
| --- | --- |
| Bait is near the ground | Automatically blocked: “am **oder** nahe dem” describes an alternative, in addition “beim Grundangeln” applies. A single edge of the place does not preserve this, even with an activity condition alone. |
| Oxygen affects fish activity | Explicit individual selection of `8 [substance]` via the existing review edit path. No new automatic type rule and no merge with `809 [concept]`. |
| Near-natural waters provide services to the environment | For this learning round reason omitted: No concrete achievement named. `DIENT_ZU Umwelt` would exchange recipients and purpose. This does not refute the original sentence. |

With `qwen3.5:9b`, the 51 stored candidates were re-examined. There was no new extraction. Prompt results: Extraction `nss-ollama-de-v47`, Review `nss-ollama-review-de-v63`, final audit `nss-quality-audit-de-v26`.

```text
Re-Review: 8 accepted, 41 rejected, 2 pending
Re-review duration: 00:00:37.529
After the two documented individual decisions: 9 accepted, 42 rejected, 0 pending

Standard final audit: 7 passed, 2 reopened
Final audit duration: 00:00:29.634
Coverage warnings without a reliable new candidate: 5
Final result: 7 accepted, 42 rejected, 2 pending
```

Both supplemented equipment and the oxygen claim passed the regular final audit with model value `1.0` each. The two reopened claims are other candidates:

- `Rolle --NIMMT_AUF--> Schnur`: The model objects to the independent meaning of the node name “Rolle”. The wording is present in the evidence. Whether a more precise designation is necessary remains to be checked. No automatic renaming follows from the model verdict.
- `Wissen über Tiere --VERBUNDEN_MIT--> Verantwortung für die Natur`: The model statement confirms the wording, but the judgment remains `review` with `0.95`. It was not reinterpreted as a passed test.

The five coverage notes cover history, lifestyles, catch assessment, avoidable suffering and the review of current regulations. It did not create a certain additional candidate. A completed audit for the entire text is still not available. Next, the two reopened claims of the same fishing text remain to be clarified.

**91 passed targeted tests and complete ingestion tests** After the final protection of article-dependent bendings, the current confirmed candidates were again deterministically examined. Core and schema were not changed in this follow-up.

Artifacts under `build/fishing-details-20261203/`: `baseline.json`, `recheck.log`, `before-decisions.json`, `manual-decisions.json`, `audit.log`, the review file `reviews/60455ec6390f747cd821.review.json`, test protocols and `integrity-check.json`. Decisions were only saved in this test review file. Real database, test database, source text and previous review files remain unchanged. Nothing learned,

## 8 December 2026 · Resolving references and explicit associations

Two more complete source checks have been added for the two reopened Angel-claims. A sentence like “Die Rolle gibt Schnur frei und nimmt sie wieder auf” binds the recording to the same explicitly mentioned object. The original term is retained. NSS invents no renaming or alias. A closely recognized confusion of the memory type `concept` with a professional classification may be verified exactly once independently. First and second judgments remain in `structure_recheck`. A negative second judgment continues to lead to an open claim.

“Eng miteinander verbunden” receives `qualifiers: {"degree":"strong"}` for existing candidates. This means that both original association candidates from the three-replacement remain complete. The source recovery does not generate a complete crosslinking of the term list. The relationship remains a general association. It does not assert identity, causality or direct physical connection. The strength note does not change either model value or learning weight. Details are given under [Evidence and close connections](qualified-claims.en.md#unambiguous-references-and-explicit-associations).

The new isolated test copy was created exclusively reading from the unchanged original database. For the complete review, the secured status before the previous individual decisions was used. After that, only the documented oxygen type selection and the justified rejection of the indeterminate environmental services were re-applied. Previous review files remained unchanged. Model: `qwen3.5:9b`. Prompts v48/v64/v27.

```text
Re-Review: 8 accepted, 41 rejected, 2 pending
Extractions repeated during re-review: 0
Re-review duration: 00:00:37.795
After applying the previous individual decisions: 9 accepted, 42 rejected, 0 pending

Final audit: 7 passed, 2 reopened
One-time structural rechecks: 1
Approvals with complete evidence and a positive model verdict: 1
Final audit duration: 00:00:33.218
Coverage warnings without a reliable new candidate: 5
Final result: 7 accepted, 42 rejected, 2 pending
```

The previously open connection `Wissen über Tiere --VERBUNDEN_MIT--> Verantwortung für die Natur` is now available with full strength indication. The positive model verdict remains unchanged at `0.95`. The existing special approval path additionally requires full evidence and all other rules. An explicitly higher threshold would continue to block this path.

The remaining points show limits of the local auditor:

- **The reel holds the line:** After the original objection against the memory type, the second judgment requires an additional limitation of time. It denies the recording and at the same time confirms the subsequent resumption. The claim was not approved against this negative verdict. There was no further repetition for the same candidate.
- **Leisure time is closely linked to knowledge about animals:** This other pairing from the same three-replacement is now rejected. The model complains about the division and the strength note, while it confirms the pairing of knowledge and responsibility with the same hint. The rejection remains visible. It has not been adapted to the other judgment.

That's still **no passed full audit**. A new change of topic is not necessary for the next examination: Evidence and inconsistent evaluation of the two extracted associations remain the concrete test points.

**97 passed targeted tests and complete ingestion tests** Among other things, counterexamples from other subject areas are tested, false sentence references, lost strength, mere common occurrence, negation, conditions, changed relations semantics, limited review and obtaining a negative second judgment. Core and database schema have not been changed.

Artifacts under `build/fishing-final-20261208/`: `baseline.json`, `prior-audit-review.json`, `before-decisions.json`, `manual-decisions.json`, `recheck.log`, `audit.log`, `reviews/3ea70571f711da047b3f.review.json`, test protocols and `integrity-check.json`. Original database, test database, source text and previous review files remain unchanged. Nothing learned,

## 8 December 2026 · The fishing reel and the connection between leisure and knowledge

The regular final audit now confirms both requested claims:

```text
Rolle --NIMMT_AUF--> Schnur
Freizeit --VERBUNDEN_MIT--> Wissen über Tiere
  qualifiers: {"degree":"strong"}
```

The review job explains the catalog meaning of these relations. Internal storage types, extraction values and previous judgments shall not be passed to the model as part of the source claim to be checked. NSS retains it internally. In the case of narrowly identified misunderstandings about separate activities or an explicit mutual connection, a single independent review may additionally display the original text components. The display contains no desired response and does not create new relationships.

In the interim stand v29, the model already confirmed the leisure claim, but attached the placeholder `ISSUE_001`. NSS therefore kept it open. The output format v30 only allows `pass` with empty error list. A real objection still demands `review` or `reject`. Contradictory answers are blocked even if a backend disregards the output format. Old error codes were not deleted and model values were not increased.

The same nine previously confirmed claims were compared in an isolated test review file. The previous individual decisions, all candidates and their supporting evidence remained the same. Model: `qwen3.5:9b`. Prompts v48/v64/v30.

```text
Before the final audit: 9 accepted, 42 rejected, 0 pending
Final audit: 7 passed, 2 reopened
One-time structural rechecks in this run: 0
Approvals with complete evidence and a positive model verdict: 7
Coverage warnings without a reliable new candidate: 5
Final audit duration: 00:00:32.257
Final result: 7 accepted, 42 rejected, 2 pending
```

Both requested claims passed with a positive model verdict of `0.95` and full source verification. The pairing of knowledge and responsibility is also confirmed. The current outstanding points concern **Other claims**: `Angeln --BENOETIGT--> Geduld` and `Angeln --BENOETIGT--> Aufmerksamkeit`. The model confirms both with `0.95`. Without a suitable complete source verification, the general threshold `0.98` is reached there. You stay open. The full audit has therefore not yet passed. The five already known cover notes are also not done by this change.

**104 passed targeted tests and complete ingestion tests** The exams cover wrong sentence references, other topics, conditions, model vetos, stricter thresholds, received first/second parts and contradictory error lists. The seven confirmed claims also pass all fixed validation rules. Original database and test database have unchanged checksum. The original database still contains 1,202 nodes, 919 edges and 931 evidence. Core and database schema were not changed in this follow-up. The test stored no knowledge.

Artifacts under `build/fishing-audit-20261208/`: `baseline.json`, `before-audit.json`, `review-v28.json`, `review-v29.json`, the respective audit protocols, the current review file `reviews/3ea70571f711da047b3f.review.json`, test protocols and `integrity-check.json`. The previous review files remain unchanged.

## Follow-up on 8 December 2026: Patience and attention

The last two confidence cases have the same complete original evidence:

```text
Angeln erfordert Geduld und Aufmerksamkeit.
  Angeln --BENOETIGT--> Geduld
  Angeln --BENOETIGT--> Aufmerksamkeit
```

Audit-proof `explicit_requirement_clause` is now examining such simple requirements. It binds a complete object to one or two main words associated with “und”. It also applies outside the fishing text, such as “Der Betrieb benötigt Strom und Wasser”. An owner's cover like `Kühlung des Motors` remains. Alternatives, quantities, descriptions, conditions, negations, unclear references to earlier terms and other subsets do not meet this narrow pattern. Existing candidates will be tested and no new extractions will be created. [Rules and examples](qualified-claims.en.md#additional-source-patterns).

The existing special approval path remains unchanged: positive model verdict from `0.95`, complete source verification and all normal tests. The general threshold remains `0.98`. A stricter user setting continues to block the special approval. Rejections or error codes are not overruled and model values are not increased. Audit status v31 invalidates older audit-approvals. Extraction prompt v48 and second test prompt v64 remain unchanged.

At `qwen3.5:9b`, the same nine claims were re-checked regularly in an isolated test copy. The previously documented oxygen type selection and the rejection of the indeterminate environmental services remained. There was no new extraction run and no new manual approval.

```text
Final audit: 9 passed, 0 reopened
Approvals with complete evidence and a positive model verdict: 9
Semantic rechecks: 0
Coverage warnings without a reliable new candidate: 5
Final audit duration: 00:00:35.562
Final result: 9 accepted, 42 rejected, 0 pending
Final audit passed. Atomic commit is available.
```

Both patience and attention passed with the original model score of `0.95` and the newly logged source check. All seven previously confirmed claims also passed. Approval applies only to this test review. Nothing has been included in the knowledge database. The five known cover notes remain. The passed audit therefore does not mean complete extraction of all contents of the fishing text. For further robustness tests, a text from another topic is now useful.

**107 passed targeted tests and complete ingestion tests** The new positive test failed before the correction and persists afterwards. In addition, other topics were tested, both enumerations, full ownership, alternatives, restrictions, wrong direction, foreign relations semantics, model vetos, stricter thresholds and regular audit logging without further model inquiries.

The checksums of original database, test database, source and previous review files are unchanged. The original database also contains 1,202 nodes, 919 edges and 931 evidence. Core and database schema have not been changed. Nothing learned,

Artifacts under `build/fishing-requirements-20261208/`: `baseline.json`, `before-audit.json`, `previous-audit.json`, `audit.log`, `ingest-tests.log`, `reviews/3ea70571f711da047b3f.review.json` and `integrity-check.json` with test results, evidence and integrity comparison.
