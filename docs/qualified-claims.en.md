# Represent quantities, conditions and scope

[Deutsch](qualified-claims.md) · [Documentation](README.md)

Starting with NSS 1.4.29, an edge can carry `qualifiers`. They describe the scope of **one claim** without creating a separate word or relation for each variation.

| Subject | Relation | Object | Claim qualifier |
| --- | --- | --- | --- |
| Water molecule | BESTEHT_AUS | Hydrogen atom | Number per molecule: 2 |
| Water molecule | BESTEHT_AUS | Oxygen atom | Number per molecule: 1 |
| Composition of fresh water | HAENGT_AB_VON | Rock layers and soils | Strong dependence on those through which the water flowed |

`Wasser` (water), `Wassermolekül` (water molecule) and `Wasserstoffatom` (hydrogen atom) remain separate nodes. A shared connection implies no identity. The hydrogen atom has a reusable name. Putting the count on each edge lets different molecules refer to the same node with different counts. The count applies to one subject.

The property “composition” belongs to fresh water. The group “rock layers and soils” stays together with its condition. Splitting it into two independent, unconditional claims would change the meaning. The property name currently includes the owner. There is no separate ownership edge.

## Supported information

The [Wood verification](validation-wood.en.md) complements closely bound patterns for component lists, property owners, purpose-bound requirements and explicit reductions. For example, `Holzzerstörende Pilze --BENOETIGT--> geeignetes Holz` retains purpose `condition=für ihr Wachstum`. In case of a loss of roles, strength, owner or condition, the same lock applies in preliminary review and final audit. The examples and control cases also use other materials and topics.

`KANN_AUFNEHMEN`, `KANN_ABGEBEN` and `KANN_ZERLEGEN` preserve the possibility of existing base relations `NIMMT_AUF`, `GIBT_AB` and `ZERLEGT`. Their availability in the catalogue is not proof that a certain sentence supports them. Unclear references are also left with these relationship types. An explicitly formulated category reference is modelled as `IST_ZUGEORDNET_ZU`. This does not equate the general class to a single specimen or to its upper class.

Other limited sentence patterns also get the cause of a change and the scope of a subsequent property statement. For example:

```text
Unterhalb des Fasersättigungsbereichs verändert eine Änderung des gebundenen
Wassers das Volumen des Holzes.

Änderung des gebundenen Wassers --VERAENDERT--> Volumen des Holzes
  condition=unterhalb des Fasersättigungsbereichs
```

The substance involved alone is not the event that causes a change here. Both remain separate. At “Holz kann Wasser aufnehmen und abgeben. Bei Kontakt mit Luft hängt sein Feuchtegleichgewicht von der relativen Luftfeuchtigkeit und der Temperatur ab”, the `Bei` condition belongs to the dependence of the moisture balance. The complete two sentences remain in evidence. The condition is not applied retroactively to the two processes. Unrecognized connection sentences or subsequent restrictions remain blocked.

`WIRD_EINGELAGERT_IN` represents an expressly mentioned storage:

```text
Lignin --WIRD_EINGELAGERT_IN--> pflanzliche Zellwände
```

The relation is directed, positive, asserted and not transitive. Their subject is the stored material, their object is the receiving material or structure. It does not claim identity or inverted storage. The plural form `WERDEN_EINGELAGERT_IN` is shown on the same catalog entry. These candidates also need source evidence, second review and audit.

```json
{"count": 2}
```

`count` is an integer number from 1 to 1,000,000,000. It is only allowed at `BESTEHT_AUS` and `ENTHAELT`. Fractures, approximate quantities, number ranges and units are not supported as `count` and must not be converted into an exact number.

```json
{"degree": "strong", "condition": "durch die das Wasser geflossen ist"}
```

`degree` is `strong` (strong), `weak` (weak) or `barely` (low). `barely` means no zero effect and no negative evidence. `condition` retains the restriction as text: one line without outer spaces, maximum 1000 UTF-8 bytes. Unknown fields are rejected. `{}` means a claim without this information.

Frequency and limited quantities are also maintained at the claim:

| Field | Permitted values | Meaning |
| --- | --- | --- |
| `frequency` | `often`, `particularly_often`, `rarely`, `sometimes` | common, especially common, rare, sometimes |
| `subject_quantifier` | `many`, `some`, `few` | many, some/some, few of the output node |
| `object_quantifier` | `many`, `some`, `few` | many, some/some, few of the target node |
| `proportion` | `predominantly` | Major share, only `BESTEHT_AUS`/`ENTHAELT`. No exact percentage |
| `effect_scope` | `direct` | direct effect, currently only `VERAENDERT` |

The role refers to the direction of the stored edge. Example

```text
Source: Viele Sandkörner entstehen durch die Verwitterung von Gestein.
Verwitterung von Gestein --VERURSACHT--> Sandkörner
  qualifiers: {"object_quantifier":"many"}

Source: Besonders häufig besteht Sand aus Quarz.
Sand --BESTEHT_AUS--> Quarz
  qualifiers: {"frequency":"particularly_often"}

Source: Viele Wüstensande sind sehr fein und besitzen eine recht gleichmäßige Körnung.
Wüstensande --BESITZT--> recht gleichmäßige Körnung
  qualifiers: {"subject_quantifier":"many"}
```

Thus, the existing concept `Sandkörner` can be reused without creating a new node “Viele Sandkörner”. `many` does not mean an exact number and never “alle”. Frequency is neither a measured rate nor the confidence of the claim. A complete proof and a positive model verdict remain necessary.

## Proportions, scope of effects and temperature conditions

```text
Source: Bauteile bestehen überwiegend aus Aluminium.
Bauteile --BESTEHT_AUS--> Aluminium
  qualifiers: {"proportion":"predominantly"}

Source: Salz verändert die Leitfähigkeit beim Abkühlen kaum.
Salz --VERAENDERT--> Leitfähigkeit
  qualifiers: {"condition":"beim Abkühlen","degree":"barely"}
```

`proportion` distinguishes composition from frequency: “überwiegend aus Aluminium” means neither “oft aus Aluminium” nor a invented percentage. The new directed, non-transitive relation `VERAENDERT` says that the subject changes the named object. “kaum unmittelbar” retains both words: `degree=barely` and `effect_scope=direct`. This does not lead to a claim concerning indirect effects or the overall effect.

Example from the ice text:

```text
Bereits schwimmendes Meereis --VERAENDERT--> Meeresspiegel
  qualifiers: {"condition":"beim Schmelzen","degree":"barely","effect_scope":"direct"}
```

The subject remains completely “Bereits schwimmendes Meereis”. The supporting evidence shall remain the entire original set, including its justification. A proposal such as `VERAENDERT_KAUM` is only disassembled in relation and claim qualifiers with a completely appropriate proof, not registered as a relationship alias.

Also an explicitly named maximum may not be shortened to the general property. From the immediately adjacent sentences “Eine weitere Besonderheit des Süßwassers zeigt sich bereits vor dem Gefrieren. Seine größte Dichte besitzt es bei ungefähr vier Grad Celsius.” becomes:

```text
Süßwasser --BESITZT--> größte Dichte
  qualifiers: {"condition":"bereits vor dem Gefrieren; bei ungefähr vier Grad Celsius"}
```

Both expressly stated restrictions are retained. “Ungefähr” is not removed and the number is not converted. The automatic resumption is limited to a narrow adjacent sentence form and a suitable strong genitive direction. Another owner, inserted sentence, paragraph change or a different condition prevents this source verification.

If the first model response leaves out such a fully verifiable claim, NSS can supplement it with `extraction_method=literal_qualified_source`. A false proposal such as `Süßwasser --BETRAEGT--> ungefähr vier Grad Celsius` will not be replaced by an approved or concealed proposal. The independent supplement contains the complete proof, passes through all normal tests and still requires a positive judgment of the second model test as well as the final audit. This supplement does not generate any additional extraction call. It does not guarantee a complete recording of any written texts.

At “Viele kleine Luftblasen und Risse streuen das Licht ...”, the first group can be tested as `kleine Luftblasen --STREUT--> Licht` with `subject_quantifier=many`. The quantity is not transferred unchecked to “Risse”. The second reference remains unclear. This rule applies only to the limited form of scattering, not to joint operations such as “A und B bilden eine Mischung”. “Seine Kristallflächen streuen ...” also does not automatically claim over the entire owner. A comparison like “mehr Strahlungsenergie” is blocked without a cleanly illustrated comparison cover.

All new information remains part of the edge identity and is also included in Recall, Answers and Visualizer display. Schema 2 and `nss-learn/2` remain in place. The current core build of 1.4.29 is required.

## Who changes what?

The occurrence of a term in the evidence is not sufficient for a relationship. Example

```text
Source: Gelöste Stoffe können diesen Wert verändern.
        Salzwasser gefriert deshalb erst bei niedrigeren Temperaturen als Süßwasser.

Rejected: Salzwasser --VERAENDERT--> Gefrierpunkt
Reason: “verändern” (change) refers to “gelöste Stoffe” (dissolved substances), not “Salzwasser” (salt water).
```

NSS checks the explicitly named polluter for limited active rates of change. A name in the following sentence must not take over the previous verb. `Gelöste Stoffe --VERAENDERT--> Gefrierpunkt` would also be too strong here: “können” describes a possibility. In addition, “diesen Wert” must be dissolved on the basis of an explicit reference, including owners and conditions. Therefore, the new test does not automatically replace the polluter, nor does it independently supplement a supposedly correct replacement claim.

This lock applies in preliminary review, automatic approval and final audit. It is not a complete German sentence analysis and does not create a new approval rule. Passive forms, changeovers and complex ancillary rates continue to pass through the existing tests. Their roles will not be affected by this limited pattern. Examples with pressure, conductivity and frequency test the same behavior outside the ice theme.

## Alternative materials and affected properties

“Kunstköder bestehen aus Gummi, Metall oder Kunststoff” mentions alternatives. NSS rejects individual, unlimited `BESTEHT_AUS`-edges produced from them. The same lock applies to corresponding `ENTHAELT`-claims. A number, frequency, confidence or a large part does not represent the selection. The original evidence remains intact. The alternatives themselves are not yet stored as a knowledge structure. An ordinary “und” list is not blocked by this new rule. Alternatives in another claim are not transferred to the current composition.

In influence relationships, property and owner are separated:

```text
Source: Fische sind wechselwarme Tiere.
        Ihre Aktivität wird unter anderem von Wassertemperatur und Sauerstoff beeinflusst.

Aktivität der Fische --WIRD_BEEINFLUSST_VON--> Wassertemperatur
Aktivität der Fische --WIRD_BEEINFLUSST_VON--> Sauerstoff
```

The corresponding active direction is also verifiable:

```text
Wassertemperatur --BEEINFLUSST--> Aktivität der Fische
```

Which form will be tested depends on the extracted candidate. NSS does not automatically create both directions. Cause and affected property must not be exchanged during rewording.

`Fische` alone would be a different reference. The narrowly defined addition requires an expressly mentioned pluralist owner and immediately thereafter “Ihre <Eigenschaft> wird … beeinflusst”. The complete original section and the change to the node names are logged. Sales changes, inserted owners, ambiguous groups, negation, modality or alternative influencing factors do not allow this proof. He does not create an identity edge and does not advise grammatical bending.

Even with explicit active and passive property sentences such as “Temperatur beeinflusst die Leistung der Motoren”, the goal cannot be shortened to `Motoren` or `Leistung`. Lists of several properties remain subject to the previous tests. This rule does not treat them as a single obsessed property.

Preliminary review, automatic review and audit apply the locks. A fully completed claim still needs a positive model verdict. In the existing special audit path, logged detection is `adjacent_owned_property`. Thresholds and model values do not change. Several existing hits for `Sauerstoff` remain open regardless of this. The content repair does not allow an automatic node merge or the untested choice of a type.

## Descriptions of objects used and alternative locations

A usage relationship retains the subject-matter described in full:

```text
Source: Das Fliegenfischen verwendet leichte künstliche Fliegen und eine spezielle Schnur,
        die den Wurf ermöglicht.

Fliegenfischen --VERWENDET--> leichte künstliche Fliegen
Fliegenfischen --VERWENDET--> spezielle Schnur
```

If a part of the description is missing in the candidate, NSS supplements it only from a clearly matching, coherent group of words in the original sentence. The change is with the unchanged quote under `source_repairs`. No identity edge is created for the shortened concept. Preliminary review and audit also recognize old, not yet corrected approvals with missing descriptions.

The proof supports simple positive sentences with `verwendet`/`nutzt` and lists of independent objects. The descriptions remain literal. The proof is not general grammatical normalization. A narrowly recognized relative set over an enabled function may follow in the evidence. Other relative sentences, conditions, negations, alternatives, quantities and ambiguous common words are not repaired automatically. Example

```text
Source: Das Labor verwendet feine Filter und grobe Filter.
Candidate: Labor --VERWENDET--> Filter
Result: no unique completion. The shorter claim remains blocked.
```

The existing tests for article-dependent diffraction remain active. Therefore, “einen porösen Filter” must not be approved solely on the basis of this proof of grammatically incomplete node name `porösen Filter`.

Complete detection still requires a positive model verdict. In the existing special audit path, Rule `complete_used_object` states that limit values and original model values remain unchanged.

“Beim Grundangeln liegt der Köder am oder nahe dem Boden” contains both an activity reference and a place alternative. A single `NAHE_BEI` edge loses the alternative. An addition `condition: Beim Grundangeln` does not solve this problem either. Such candidates will be postponed until their full meaning can be demonstrated. The source text will not be misjudged.

Type ambiguity remains a separate decision: for the Angel-review file `Sauerstoff` was explicitly chosen as existing nodes `8 [substance]`. This is a documented individual decision, not a general rule, to prefer substance nodes compared to `concept`. The second oxygen node was not merged. “Wichtige Dienste für die Umwelt” was omitted for this learning round due to the indeterminate performance. `DIENT_ZU Umwelt` would not be a meaningful substitute.

## Unambiguous references and explicit associations

```text
Source: Die Rolle gibt Schnur frei und nimmt sie wieder auf.
Rolle --NIMMT_AUF--> Schnur
```

The detection binds a single named object to the subsequent re-recording of the same actor. Conditions, negations, additional objects or other actors do not meet it. “Wieder” does not mean an invented frequency like `often`. There is neither a renaming to “Angelrolle” nor an alias. The memory type `concept` itself is not a claim about which class the concept belongs technically. A real ambiguity still remains to be examined.

Therefore, the auditor receives only the claim to be audited: both names, relation and relation semantics, position to the claim, claim qualifiers, context as well as original evidence and neighbouring reference text if applicable. Memory types, extraction confidence scores, memory hits and previous judgments are not additional source claims and are not passed on to this model call. NSS retains this information internally for node resolution, fixed tests and traceability. This also applies to the limited model verifications.

The review job explains the relation: `NIMMT_AUF` can also refer to a re-recording and does not claim simultaneity with another act or continuous recording. A sentence with several actions may support a single substantiated partial statement. Actual conditions, negations, quantities and modalities of this partial statement must continue to be maintained.

If the model only complains of the generic type of memory as an inadmissible classification, it is permissible to carry out an independent verification (`storage_type_label_misread`). It receives the original evidence and the unchanged candidate fields, but not the desired answer or the previous justification. A still negative or insufficient judgment remains blocked. There is at most one such inspection and no chain of repetitions. In case of positive judgment, the full source verification is `explicit_return_uptake`. The existing audit thresholds remain the same.

```text
Source: Planung und Ausführung sind eng miteinander verbunden.
Planung --VERBUNDEN_MIT--> Ausführung
  qualifiers: {"degree":"strong"}
```

An expressly mentioned close connection receives `degree: strong`. The limited detection supports two or three complete concepts, also in “X zeigt, wie eng … miteinander verbunden sind”. It checks existing candidates against the entire sentence and does not produce edges from mere common occurrences. Source recovery explicitly does not generate a complete cross-linking of the list from these evidence records. `VERBUNDEN_MIT` describes here a general symmetrical association: neither equality nor cause nor direct physical direction. Indirect paths, conditions, negations and modalities are not part of this model. Complete concepts such as “Verantwortung für die Natur” must not be shortened to “Natur”.

The strength note belongs to the claim. It neither increases source reliability nor automatically the learning weight and is not a calibrated model confidence. Old approvals without this expressly stated notice are locked in the audit before the model test. Also a complete note does not replace a positive model verdict. `review` or `reject` is not reinterpreted to `pass` solely because of a supporting statement.

The review job also explains that this strength is qualitative. “Eng” therefore does not require a invented number measurement. The explanation sets out the meaning of the existing data field. If a concrete candidate is proven, the model must continue to examine the full original section.

If the examiner confuses any other activity or other expressly related concept with a missing condition in such a complete proof, NSS may check independently once. The reasons are `coordinated_predicate_scope_misread` and `mutual_association_scope_misread`. The additional entry `source_structure` shows only parts of the same evidence:

```text
Rolle / Schnur:
  Actions: "gibt Schnur frei", "nimmt sie wieder auf"
  Reference: "sie" → "Schnur"

Freizeit / Wissen über Tiere:
  All terms mentioned: Freizeit, Wissen über Tiere, Verantwortung für die Natur
  Evidence words: "eng", "miteinander verbunden"
  Existing pair to check: the first two terms
```

The model must test this cutting itself on the original. It receives neither the first judgment nor a desired answer. `structure_recheck` preserves both judgments and the text. A further objection remains open. Further semantic verifications of the same candidate are not appended.

Starting with Audit-Prompt v30, the output format for `pass` requires an empty error list (`issue_codes: []`). A genuine objection requires `review` or `reject` with appropriate justification. Placeholders such as `ISSUE_001` are not a meaningful error description. If a model delivers `pass` together with error codes, the claim remains open. NSS does not delete such codes retrospectively and does not increase any model value. This is also true in the case of a supporting explanatory statement.

## Size ranges and quantity scope

An explicitly mentioned area remains with both limits and its unity in the concept. It is not yet a structured number interval for computational queries:

```text
Source: In der Geologie bezeichnet man Teilchen zwischen 0,063 und 2 Millimetern als Sand.
Teilchen zwischen 0,063 und 2 Millimetern --WIRD_BEZEICHNET_ALS--> Sand
  qualifiers: {"condition":"In der Geologie"}
```

NSS does not round or convert these values and does not add any claims about whether the boundaries are included. The technical context must not be omitted.

A directly adjacent set of uses may resume a clearly imported raw material, material or building material:

```text
Source: Kork ist ein Werkstoff. Er wird für Dämmung verwendet.
Kork --WIRD_VERWENDET_FUER--> Dämmung
```

Several possible subjects, an object introduced in between, a change of paragraph or a different modality do not allow this automatic repair. This is not a general pronoun resolution. In the case of compositions, a target must also not be taken from another sentence or another predicate: No edge `Mischung --BESTEHT_AUS--> Kies` follows from “Die Mischung besteht aus Sand. Der Untergrund besteht aus Kies.”.

## Learning contract and test command

For qualified claims `nss-learn/2` is required. Example content for `build/molekuel.json`:

```json
{
  "protocol": "nss-learn/2",
  "source": {"kind": "document", "locator": "example:molekuel"},
  "item": {"external_ref": "satz-1", "content_hash": "example:atomanzahl"},
  "claims": [
    {
      "subject_type": "concept",
      "subject_name": "Wassermolekül",
      "relation": "BESTEHT_AUS",
      "object_type": "concept",
      "object_name": "Wasserstoffatom",
      "stance": "support",
      "extraction_confidence": 1.0,
      "qualifiers": {"count": 2}
    },
    {
      "subject_type": "concept",
      "subject_name": "Wassermolekül",
      "relation": "BESTEHT_AUS",
      "object_type": "concept",
      "object_name": "Sauerstoffatom",
      "stance": "support",
      "extraction_confidence": 1.0,
      "qualifiers": {"count": 1}
    }
  ]
}
```

Preview on a separate test database:

```powershell
.\scripts\nss.ps1 --db .\build\qualifier-demo.db --json learn batch .\build\molekuel.json
```

Relevant section of the output:

```json
{"committed":false,"claims":[{"relation":"BESTEHT_AUS","qualifiers":{"count":2}},{"relation":"BESTEHT_AUS","qualifiers":{"count":1}}]}
```

The actual output also contains nodes, sources and change numbers. `--commit` would write the tested plan atomically into this test database. The core checks data form and consistency. It does not independently assess the technical truth of a directly submitted learning plan. The Ollama review therefore remains its own, upstream process.

## Review and source check

Ollama receives the claim qualifiers during extraction, second review and final audit. A subsequently changed number or condition invalidates the previous audit. `review recheck --pending-only` can edit the three old candidates without complete re-extraction.

The automatic source check initially supports narrow, verifiable sentence forms: specifically named molecules with atomic numbers and explicitly assigned compositions with strength and condition. In addition, two limited resolutions of directly adjacent sentences are possible. In addition to the usage references described above, the following forms are supported:

- The chemical set refers to the substance, its atomic numbers and a sum formula. The immediately following sentence explicitly calls the corresponding molecule. Then the specified numbers are assigned to this molecule. Nothing is calculated from the formula itself and the neighboring sentence is not learned as an additional mass statement.
- A paragraph mentions the same substance in its introductory sentences, then its ingredients and immediately thereafter “Die Zusammensetzung”. This reference can be supplemented including “stark/schwach” and the complete condition.

The extended original section and all changes remain visible under `evidence_quote` and `source_repairs` in the review file. Another molecule name, a changing owner or a missing reference do not meet these rules. The local AI continues to check the full claim. A fixed rule alone does not give an automatic approval. Other formulations may remain open. Already stored knowledge is not proof of the resolution.

The direction of the stored edge also determines the quantity role. In “Viele Sandkörner entstehen durch Verwitterung” the grains of sand are the grammatical subject, but the goal of the edge `Verwitterung --VERURSACHT--> Sandkörner`. `object_quantifier=many` is therefore the appropriate quantity. At “Viele Werkstoffe sind sehr hart und besitzen eine hohe Festigkeit” “sehr” describes the hardness. The separate claim about the strength does not take over this amplifier. Its common scope remains `subject_quantifier=many`.

If the audit confuses such candidate fields despite complete proof of sentence, an independent individual audit can compactly represent the actual structure. It does not change the claim or the model value. A new positive judgment must be passed by all the rules of approval. A new rejection remains open. For details and examples see [Audit consistency](release-1.4.29.en.md#audit-consistency-in-direction-and-quantities).

Targeted manual processing in the terminal:

```powershell
.\scripts\analyze.ps1 review decide <job-id> <item-id> --action edit `
  --subject-name Wassermolekül --object-name Wasserstoffatom `
  --relation BESTEHT_AUS --qualifiers '{"count":2}'
```

The processed claim then reads:

```text
Wassermolekül --BESTEHT_AUS--> Wasserstoffatom
Claim qualifiers: Count per subject: 2
```

`--qualifiers '{}'` expressly removes the information. When interactively editing already qualified candidates, the JSON is additionally displayed and queried. The approval does not replace the complete proof or the final audit.

## Storage and retrieval

schema 2 supplements `edges.qualifiers`. The combination of output nodes, target node, relation and canonical qualifier-JSON is unique. Various numbers, conditions, frequencies or validity catches have their own edges and own supporting evidence. The order of the JSON keys does not matter. Even the nodes merge only edges with the same claims qualifications.

A repeat certificate only strengthens this qualified claim. A different numerical value is not automatically considered as a contradiction to the other variant. For this, the claim in question must be expressly contradicted.

Recall, activation, response texts and visualizer will receive the information. Example

```text
Wassermolekül besteht aus Wasserstoffatom. [Count per subject: 2]
```

Recall and activation continue to deliver the best hit per target node. For several variants to the same destination, only the selected connection appears. Their properties remain completely intact. The visualizer shows the separate edges within its normal display limits. There is no implicit link or transfer of atomic numbers along several edges.

## Existing databases

Before the first start with the new core a backup can be created with the previous core:

```powershell
.\scripts\nss.ps1 database backup .\build\knowledge-before-schema2.db
```

When opened, NSS schema 0 or 1 migrates transactionally to schema 2. Existing edges receive `{}`. IDs, weights, accesses and evidence records are retained. Existing node names and professional claims are not repaired. An older core does not support Schema 2. Prior backup is necessary for a reverse.

`neurofs-learn/1` remains valid for previous claims without `qualifiers`. The Python/MCP bridge automatically selects `nss-learn/2` for qualified plans. The new field in the call response is additional. Existing remaining fields are retained.

## Additional source patterns

A restricted sequence of processes is given full scope:

```text
Source: Das Anlassen folgt bei vielen gehärteten Stählen auf das Abschrecken.
Anlassen --FOLGT_AUF--> Abschrecken
  qualifiers: {"condition":"bei vielen gehärteten Stählen"}
```

The quantity here describes the applicability of the sequence, not the number of processes. An old unqualified claim is locked in front of an inspection. The limited repair takes over only the complete, clear turn from the original sentence. Additional conditions and auxiliary sentences do not meet this requirement. A positive model verdict remains necessary.

For the complete evidence check of the final audit, there are also other narrow sentence forms without additional claims qualifications:

```text
Wärme entsteht durch Reibung.
  Reibung --VERURSACHT--> Wärme

Die Drehzahl des Motors beeinflusst die Leistung der Pumpe.
  Drehzahl des Motors --BEEINFLUSST--> Leistung der Pumpe

Angeln erfordert Geduld und Aufmerksamkeit.
  Angeln --BENOETIGT--> Geduld
  Angeln --BENOETIGT--> Aufmerksamkeit
```

The first form consciously turns the grammatical direction into cause → result. At “Meereis entsteht hingegen durch das Gefrieren von Meerwasser” `Gefrieren von Meerwasser` is completely preserved. `Meerwasser` alone would be another cause. The second form receives owner and property on both sides. A set of “kann”, negation, quantity indication, condition, incomplete reference or additional subset does not receive this proof.

The third form examines an expressly stated condition with `erfordert`, `erfordern`, `benötigt` or `benötigen`. A fully named item may require one or two simple main words associated with “und”, as well as “Der Betrieb benötigt Strom und Wasser”. An owner's cover like `Kühlung des Motors` remains complete. No claim about the engine will follow. The log is `explicit_requirement_clause`.

This close evidence does not treat “Geduld oder Aufmerksamkeit” or “viel Geduld”, conditions, unclear references to earlier terms or additional subsets as an unrestricted condition. Descriptions and common owners' details of the required things are not disassembled or omitted. Such sentence forms do not receive this proof for the time being. Fully recognized source sentences can now also generate missing replacement candidates. This is not yet an approval: the normal preliminary review, AI-second review and the final audit are necessary.

This supplement concerns only the existing audit-approval path: positive model verdict from 0.95 plus complete sentence level evidence and all normal tests. The general limit remains 0.98. A higher user setting disables this path. NSS logs rule and original evidence, does not increase the model value and does not overwrite any negative or contradictory model evaluation. It is a review of the content of the text, not an independent proof that each claim of the source is true in reality.

“X hat einen großen/geringen Einfluss auf Y” receives `degree=strong/weak`. “In Z entsteht durch X ein Y” receives `VERURSACHT` and the literal condition `In Z`. An explicitly introduced fist value remains a possible claim with `condition="Als Faustwert"`. Quantities and approvals must remain unchanged. These sentence patterns do not contain a list of specific subject areas.

Example output

```text
Bodenfeuchte — beeinflusst → Keimung. [Degree: stark]
```

Other formulations are not generally approved. In particular evidence a small influence no strong influence and a claim only in camps no unconditional connection.

An explicitly common scope in a narrowly recognized set of sentences is also retained:

```text
Wasser --REGULIERT--> Körpertemperatur
  qualifiers: {"condition":"im Körper"}
```

"X has a high quality. This is caused by Y. the cause refers to the complete named property, including “hohe”. Interpretations or several possible reference words do not allow this repair.

Quantities from examples, on the other hand, need a unique quantity scope. “Ein Tank kann 10.000 Liter Wasser aufnehmen” calls a capacity. A following sentence of “das gespeicherte Wasser … dabei … ungefähr 10 Tonnen” does not allow general edge `gespeichertes Wasser --BESITZT--> Masse von ungefähr 10 Tonnen`. This incomplete candidate is rejected. NSS does not take a level or calculate a stored mass from the capacity itself.

## Recover supported knowledge after an incorrect model proposal

A false proposal must not prevent the proven content of its source set from being re-examined. Closely limited complete sentence patterns therefore generate additional candidates – even if the AI has already processed the sentence with an unsuitable relation. The wrong proposal remains understandable.

```text
Source: Ein beschichtetes Kupferblech besitzt eine Lackschicht.
Unsuitable model proposal: beschichtetes Kupferblech --BESTEHT_AUS--> Lackschicht
Additional candidate:       beschichtetes Kupferblech --BESITZT--> Lackschicht
```

This is true for a new analysis and for the complete `review recheck` against an unchanged, checksum verified original file. Without the original file, no new connections are created from composite sections during the recheck. `--pending-only` continues to receive decisions taken and does not supplement this additional passage.

Explicit scopes are stored as claims:

```text
Source: Die mechanische Energie wird im Generator in elektrische Energie umgewandelt.
mechanische Energie --WANDELT_UM_IN--> elektrische Energie
qualifiers: {"condition":"im Generator"}

Source: Als Filtermittel kommen in geeigneten Anlagen Aktivkohle oder Sand in Betracht.
Aktivkohle --KANN_DIENEN_ALS--> Filtermittel
Sand       --KANN_DIENEN_ALS--> Filtermittel
qualifiers for each: {"condition":"in geeigneten Anlagen"}
```

The two possibilities do not claim to be common use or actual use in each plant. Conditions, negations, double lists with unclear assignments and ambiguous references to earlier terms do not receive a general approval.

Another limited rule of the next sentence is given to the owner of a property:

```text
Eine Maschine muss während ihrer Nutzung zugänglich und überprüfbar bleiben.
Wartung und Reinigung beeinflussen ihre Zuverlässigkeit.

Wartung   --BEEINFLUSST--> Zuverlässigkeit der Maschine
Reinigung --BEEINFLUSST--> Zuverlässigkeit der Maschine
```

An intermediate set, paragraph change or several possible owners prevent this resolution. The owner will not get out of the stored memory.

| Relation | Meaning | Example |
| --- | --- | --- |
| `LIEFERT` | Provides the result or information | Sensor → Measurement data |
| `BEWERTET` | Evaluates the specified property | Test → Shelf life |
| `ERGAENZT` | Adds something, does not replace it automatically | Measurements → Visual inspection |
| `SCHUETZT` | Protects the said objective. No absolute guarantee of protection | Cover → Surface |
| `STABILISIERT` | Stabilizes a named condition or stock | Only with appropriate supporting evidence |
| `KANN_STABILISIEREN` | Describes the possibility of stabilisation | Controller → Temperature |

The automatic treatment of the new predicates requires a complete sentence level evidence. `STABILISIERT` does not have an automatic approval rule for the time being. A new relationship or syntactic evidence alone never leads to learning. The confidence thresholds remain unchanged, as well as the barrier with negative, contradictory or insufficient model dictated. In the review, the origin is recorded with `complete_source_clause` and `literal_qualified_source` respectively.

## References across multiple sentences

Some clearly limited sentences now get their common connection. The entire original section is kept as evidence. Example

```text
Koks übernimmt im traditionellen Hochofenprozess mehrere Aufgaben.
Er trägt zur Bereitstellung von Wärme bei, unterstützt die Reduktion
und bildet ein mechanisch belastbares Gerüst für die Durchströmung.

Koks --TRAEGT_BEI_ZU--> Bereitstellung von Wärme
Koks --TRAEGT_BEI_ZU--> Reduktion
qualifiers for each: {"condition":"im traditionellen Hochofenprozess"}
```

The back reference “Er” belongs here to the explicitly mentioned task bearer. The scope remains at both claims. No equation between coke and a scaffold is derived from “bildet ein Gerüst”.

In addition, closely described process sequences with a later dependency and a named process are supported, whose “Wirkung” is taken up after explanatory interim sentences. A condition which applies only to an intermediate result shall not be transferred to the subsequent claim. Each intervening formulation must match the respective rule. A topic change, additional actor or paragraph change prevents this automatic resolution. The comparison with the original also receives paragraph boundaries, even if an AI quote removes them.

In addition to the original evidence, the auditor receives a recalculated representation of the sequence of sentences and references to earlier terms (`source_reference_structure`). This presentation is a reading aid, not a preliminary decision. The examiner shall confirm the reference independently. Existing knowledge and previous model verdicts are thus not used as sources.

In the case of fully recorded lists, the audit also receives the separate grammatical roles (`source_structure`). A clearly stated inversion statement can be checked independently once the complete source sentence mechanically occupies the roles. A negative second judgement remains binding. second review and final audit also use the same description of the catalog meanings, for example for “hilft bei” as a supporting contribution (`TRAEGT_BEI_ZU`). This description does not replace a source evidence or the review of grammatical roles.

The local second review also receives this view. In the case of long sources, it gets the complete original paragraphs to read the currently checked evidence instead of having to read the entire text again on each partial call. Paragraphs are not cut off. Non-neighbouring sections are explicitly separated. The solid tests continue to work with the full source. If evidence cannot be located safely, the complete test entry is retained.

Clear omissions within a sentence can also provide additional candidates:

```text
Filter besitzen grobe und feine Poren.
Filter --BESITZT--> grobe Poren
Filter --BESITZT--> feine Poren

Lackieren kann die Farbe und die Haltbarkeit eines Gehäuses beeinflussen.
Lackieren --KANN_BEEINFLUSSEN--> Farbe eines Gehäuses
Lackieren --KANN_BEEINFLUSSEN--> Haltbarkeit eines Gehäuses
```

Own owners for individual list parts, alternatives with “oder”, negations and common conditions do not allow such flat-rate distribution. The new rules do not contain a list of steel terms. Control cases use other topics. It is, however, a limited language pattern, not a general solution to all references to earlier terms. New candidates continue to undergo second review and final audit with unchanged confidence thresholds.

## References within longer excerpts

The Audit v41 also recognizes a complete back reference within a longer evidence if the remaining sentences are fully understood as independent statements of financial statements. The original evidence remains unchanged. The mechanical representation additionally indicates the supporting section and the context parts that have been checked. This is not an additional source or automatic approval.

Example outside the steel theme:

```text
Beim Trocknen geeigneter Proben wird zunächst ein passender Ausgangszustand
durch Erwärmen hergestellt. Anschließend folgt eine ausreichend schnelle
Abkühlung. Unter geeigneten Bedingungen entsteht dabei Kondensat.
Die erforderliche Temperatur und Abkühlung hängen von der jeweiligen
Zusammensetzung und vom Behälter ab.
Ein universeller Prozess für sämtliche Proben existiert nicht.

erforderliche Temperatur --HAENGT_AB_VON--> Behälter
  condition: Beim Trocknen geeigneter Proben
```

The general claim about the absence of a universal process does not remove the previous dependency. Also, the explicitly stated delimitation of the described process from another process is recognized: “Das Trocknen ist daher keine reine Wiederholung des Waschens.”

This enlargement remains narrowly defined. It does not accept any submissions or additions, nor incomplete sentences, other actors, ambiguous evidence or interrupted paragraph boundaries. For example, the following supplement is blocked:

```text
Dies gilt nur bei hohem Druck.
```

Such a relationship must not disappear even if the AI leaves them out in the quoted section: preliminary review and audit compare them with the verified original paragraph. Conditions are not automatically supplemented, evidence are not cut off and model rejections are not overruled by rules.

The final audit now uses the same back reference and area check as the automatic preliminary review. A manually accepted candidate without his required process area are reopened before the model test. The limits 0.98 in general and at least 0.95 with complete source verification remain. Old audits v40 are not considered as current approval. A new audit is required. The existing database schema will not be changed.

## Source check with neutral identifiers

Audit v49 checks claims with neutral identifiers, without any indication of previous approvals or expected test results. For supported catalog relations, an additional representation shows subject, relationship, object and conditions separately. It describes the candidate unchanged and is not a new proof.

```text
Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> Temperatur
  condition: bei Kontakt mit Luft
```

This edge does not claim that temperature is the only factor of influence. The other specific factor may have its own edge. Common conditions must be maintained on both. Alternatives or only factors acting jointly must not be divided indiscriminately.

A complete sentence of form “X gehört zu den Y und bildet Z” can also provide limited evidence for `IST_ZUGEORDNET_ZU`. Both predicates must fit completely into the pattern. Unknown additions are not cut off. The proof does not create an identity edge. The approval still requires at least 0.95, a non-conformist positive model verdict and all other tests. General approvals remain at 0.98.

[Measured improvements and still open cases](validation-wood-audit-20261216.en.md).
