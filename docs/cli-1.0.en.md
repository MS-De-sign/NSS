# NSS 1.4.29 · Detailed command examples

[Deutsch](cli-1.0.md) · [Documentation](README.md)

[Command reference](manual.en.md) · [Installation and first query](getting-started.en.md) · [Choose the output language](manual.en.md#language)

This guide walks through the public commands of the C++ core and the launchers that ship with NSS. Some examples show only part of the output. IDs, scores, timestamps and file sizes depend on your database. Use the IDs returned by your own commands in later steps.

**Output language** · `.\scripts
ss.ps1 database stats --language german` displays `Knoten` and `Kanten`. With `sh scripts/nss.sh database stats --language english` you see `nodes` and `edges`. For English prompts, append `--language english` to a launcher command. The sample data and quoted German sentences below retain their original wording so you can reproduce the checks. The option changes the interface language.

## Running commands, choosing a database and requesting JSON

On Windows, run commands from the project directory.

```powershell
.\scripts\nss.ps1 <command>
```

The Windows launcher and the Windows core both switch the console to UTF-8. Names such as `Wärme` should display correctly without extra PowerShell settings.

On Linux, use the shell launcher.

```bash
sh scripts/nss.sh <command>
```

Set `NSS_DB` to choose a database file. If you run the core directly, you can also pass `--db PATH`. Use `--json` for machine-readable output.

```powershell
.\scripts\nss.ps1 --json database version
```

```json
{"schema_version":2,"supported_schema_version":2}
```

## Nodes

### Create a new node

```powershell
.\scripts\nss.ps1 node create concept Feuer
```

```text
node 1 [concept] Feuer
```

`create` fails if a node of the same type already has that normalized name. For repeated imports, use `get-or-create`.

### Reuse a node

```powershell
.\scripts\nss.ps1 node get-or-create concept " Feuer "
.\scripts\nss.ps1 node get-or-create concept FEUER
```

Both commands return the same node.

```text
node 1 [concept] Feuer
```

NSS trims whitespace and compares names without regard to case. The first spelling remains the display name.

### Find an exact match by type and name

```powershell
.\scripts\nss.ps1 node find concept feuer
```

```text
node 1 [concept] Feuer
```

### Resolve a name across types

```powershell
.\scripts\nss.ps1 node resolve "WÄRME"
.\scripts\nss.ps1 node resolve Bank --type concept
```

A unique match looks like this.

```text
node 2 [concept] Wärme via=canonical
```

If several meanings match, the result lists them separately. NSS leaves the choice to you.

## Aliases, encoding repairs, duplicate detection and merges

```powershell
.\scripts\nss.ps1 node alias add 2 Hitzeenergie --kind synonym
.\scripts\nss.ps1 node alias list 2
```

```text
1  synonym  Hitzeenergie
```

An alias is a curated lookup name. Adding one creates no graph edge.

Preview the proposed repairs to incorrectly encoded names.

```powershell
.\scripts\nss.ps1 node repair list
.\scripts\nss.ps1 node repair 42
```

Apply the changes after checking the preview.

```powershell
.\scripts\nss.ps1 node repair 42 --commit
```

Find identical names under different types. This is a read-only operation.

```powershell
.\scripts\nss.ps1 node duplicate list
```

Example output

```text
feuer  1[concept] Feuer  604[Prozess] Feuer
wasser  8[substance] Wasser  811[concept] Wasser
```

Two nodes with the same spelling may have different meanings. Review each pair before merging.

For nodes of the same type, preview the merge first. Run the second command only if the preview matches your intent.

```powershell
.\scripts\nss.ps1 node merge 42 2
.\scripts\nss.ps1 node merge 42 2 --commit
```

The preview shows affected edges, duplicates, self-links and conflicts. The core blocks unsafe merges.

A merge across types needs explicit permission. Check both the source and the destination before continuing.

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type
```

```text
merge preview source=604 target=1 edges=3 duplicates=1 cross_type=yes cross_type_allowed=yes can_commit=yes
```

Commit only after reviewing the preview.

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type --commit
```

The source disappears and the target keeps its type. Cross-type merges require the same normalized name. A self-link or conflicting evidence blocks the merge. `--allow-cross-type` alone leaves the database unchanged.

## Relation catalog

```powershell
.\scripts\nss.ps1 relation list
.\scripts\nss.ps1 relation describe KÖNNEN_VERURSACHEN
```

Excerpt

```text
KANN_VERURSACHEN family=causal base=VERURSACHT modality=possible
polarity=positive direction=directed transitive=no
```

NSS maps grammatical variants to canonical names. It keeps `KANN_VERURSACHEN` (can cause) separate from `VERURSACHT` (causes).

### Approve a reviewed relation type

Add a relation only after checking that its meaning is new.

```powershell
.\scripts\nss.ps1 relation add BESTAEUBT `
  --family biological `
  --base BESTAEUBT `
  --inverse WIRD_BESTAEUBT_VON `
  --description "Überträgt Pollen auf eine Blüte" `
  --commit
```

```text
added relation BESTAEUBT family=biological base=BESTAEUBT
```

Saving requires `--commit`. Choose a unique name of up to three words and 40 characters without digits. The description needs at least two words and 12 characters. Check the family, base, polarity, direction and inverse. For a negative relation, `--base` must refer to an existing positive relation.

## Create edges manually

```powershell
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
```

```text
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
```

Direction matters. Two nodes can have multiple relations. Repeating the same connection produces no duplicate edge.

## Sources and information items

Register the origin of the information.

```powershell
.\scripts\nss.ps1 source get-or-create document wissen/feuer.txt `
  --name "Feuertext" --independence-key herausgeber-a --reliability 0.9
```

```text
source 1 document wissen/feuer.txt reliability=0.9 independence_key=herausgeber-a
```

Give each version of the source its own content hash.

```powershell
.\scripts\nss.ps1 item get-or-create 1 abschnitt-1 sha256:abc123
```

```text
item 1 source=1 ref=abschnitt-1 hash=sha256:abc123
```

Update the source reliability.

```powershell
.\scripts\nss.ps1 source reliability 1 0.8
```

NSS recalculates affected edges using all available evidence.

## Add and inspect evidence

Record support for a claim.

```powershell
.\scripts\nss.ps1 evidence observe 1 1 2 ERZEUGT support --confidence 0.95
```

Record a conflicting observation from a different information item.

```powershell
.\scripts\nss.ps1 evidence observe 2 1 2 ERZEUGT contradict --confidence 0.7
```

Inspect the evidence behind the edge.

```powershell
.\scripts\nss.ps1 evidence list 1
.\scripts\nss.ps1 evidence explain 1
```

Excerpt

```text
edge 1: Feuer --ERZEUGT--> Wärme
support=1 contradict=1 confidence=0.84
source=document:wissen/feuer.txt stance=support extraction_confidence=0.95
source=document:wissen/gegenbeispiel.txt stance=contradict extraction_confidence=0.70
```

Conflicting evidence affects the assessment. Both the original claim and the source remain available for inspection.

## Atomic learning batches

A manifest describes a source, a specific version of it and the claims to import.

```json
{
  "protocol": "neurofs-learn/1",
  "source": {
    "kind": "document",
    "locator": "wissen/feuer.txt",
    "independence_key": "herausgeber-a",
    "reliability": 0.9
  },
  "item": {
    "external_ref": "abschnitt-1",
    "content_hash": "sha256:abc123"
  },
  "claims": [
    {
      "subject_name": "Feuer",
      "relation": "ERZEUGT",
      "object_name": "Wärme",
      "stance": "support",
      "extraction_confidence": 0.95
    }
  ]
}
```

Preview the batch first.

```powershell
.\scripts\nss.ps1 --json learn batch .\learn.json
```

```json
{
  "protocol":"neurofs-learn-report/1",
  "committed":false,
  "changes":{"new_nodes":2,"new_edges":1,"new_evidence":1},
  "claim_count":1
}
```

Commit the batch after checking the preview.

```powershell
.\scripts\nss.ps1 --json learn batch .\learn.json --commit
```

A successful write returns `committed: true`. A single invalid claim rolls back the entire batch.

Since 1.4.27 a generic `concept` can reuse an unambiguous exact match of a more specific type. For example, an existing `Wasser [substance]` prevents creation of another generic node. If the name is ambiguous, preview and commit stop. Specify the intended type.

Use the previous learning report to preview a rollback. For an import made through review, prefer `review rollback`, which creates a backup automatically before writing.

```powershell
.\scripts\nss.ps1 --json learn rollback 32 `
  --source-id 10 `
  --expected-evidence 71 `
  --expected-new-edges 63 `
  --expected-new-nodes 66 `
  --remove-source
```

Excerpt

```json
{
  "protocol":"nss-learn-rollback-report/1",
  "committed":false,
  "evidence_removed":71,
  "edges_removed":63,
  "edges_recomputed":8,
  "nodes_removed":66
}
```

Use `--commit` to perform the rollback. Repeat `--remove-relation NAME` for each explicitly selected, unused relation you want removed.

## Recall

```powershell
.\scripts\nss.ps1 recall 1 --depth 3 --limit 20 --min-score 0.05
```

```text
2  concept  Wärme    score=0.900000  depth=1
3  concept  Heizung  score=0.581400  depth=2
```

Multiply `weight × confidence` for every edge in the path. Multiply by `0.85` for each step after the first. NSS avoids cycles and returns each target only once, using its best score.

Save a trace of this query to a file.

```powershell
.\scripts\nss.ps1 recall 1 --depth 2 --trace .\build\recall.jsonl
```

## Activation with a search budget

```powershell
.\scripts\nss.ps1 activate 1 --depth 3 --limit 20 --min-score 0.05 `
  --budget 256 --family causal --direction both
```

```text
activation root=1 evaluated=18/256 budget_exhausted=no
2  concept  Wärme  ->ERZEUGT  family=causal modality=asserted score=...
```

Choose `--direction out` for outgoing edges, `in` for incoming edges or `both` for both directions. `--recency-half-life-days 30` rewards recent evidence at query time and leaves stored values intact.

## Database status and maintenance

```powershell
.\scripts\nss.ps1 database stats
```

```text
nodes=3 edges=2 sources=1 items=1 evidence=2
database_bytes=... wal_bytes=... reclaimable_bytes=...
```

Run the quick integrity check or request the full check.

```powershell
.\scripts\nss.ps1 database check
.\scripts\nss.ps1 database check --full
```

```text
database check passed: mode=full schema=1 foreign_key_violations=0
```

Make an online backup.

```powershell
.\scripts\nss.ps1 database backup .\backup\wissen.db
```

Preview the restore first. The second command replaces the active database.

```powershell
.\scripts\nss.ps1 database restore .\backup\wissen.db
.\scripts\nss.ps1 database restore .\backup\wissen.db --commit
```

NSS automatically creates and verifies a backup of the current database before restoring.

Update the query planner's statistics and optionally reclaim unused pages.

```powershell
.\scripts\nss.ps1 database optimize
.\scripts\nss.ps1 database optimize --vacuum
```

Allow extra disk space and exclusive access for `vacuum`.

## Text analysis, answers, MCP and the visualizer

Preview an analysis.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt
```

Save the result.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --commit
```

Ask Ollama to extract candidates and create a review file for manual inspection.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --review
```

Example output

```text
NSS ingestion review_required: 3 candidates not saved, review required
  Review file: ...\ingestion\<job-id>.review.json
```

Ask the local model for a second opinion before you review the candidates.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Excerpt

```text
Chunk 1/49: memory comparison (3 exact matches, 5 with related knowledge)
0001: preview (12 candidates, 8 auto-accepted, 2 auto-rejected, 2 pending)
Final review after merging: 8 accepted, 2 rejected, 2 pending
Memory comparison: 4 new, 3 support existing knowledge, 1 linked to prior knowledge
Total runtime: 00:14:37.482 (877.482 seconds)
```

Since 1.4.29 the comparison distinguishes a successful lookup from a read failure or a deliberately disabled lookup.

```text
Chunk 3/5: accounted for legacy encoding on 1 stored edges while reading
Chunk 4/5: memory comparison (0 exact matches, 1 with related knowledge, 2 unavailable)
Memory comparison: 4 new, 1 linked to prior knowledge, 2 comparison unavailable
```

The encoding notice means that NSS decoded an older relation name while reading. The stored data remains unchanged. If comparison is unavailable, for example because the database is missing or damaged, NSS cannot tell whether a claim is new. It excludes such claims from the new count. `--no-memory-context` reports disabled comparisons separately. Both cases still require the original source check and final audit. Neither permits alias assignment.

The next analysis or recheck uses these rules. Older reviews remain intact. Summaries and interactive displays use the stored `available=false` flag to correct the old status.

Each chunk reports the intermediate result of one model call. The final count reflects the merged review file. Removing duplicates and reclassifying unknown relations can change the totals.

The interactive menu presents the remaining open candidates. The review file also records automatic decisions.

Here is how the menu identifies a claim recovered in full from the source.

```text
Süßwasser --BESITZT--> größte Dichte
Added a fully supported claim with its qualifiers. All checks still apply.
```

The temperature condition appears under claim qualifiers. This notice explains where the candidate came from. All checks still apply.

Since 1.4.4 NSS checks the predicate, grammatical roles, subject, object, negation and entire evidence excerpt before automatic acceptance. A custom relation remains open even at high confidence because a person defined its domain-specific meaning. NSS normalizes common variants first.

```text
ENTWICKELTE / ENTWICKELTEN    → ENTWICKELT
NUTZT / VERWENDETE           → VERWENDET
FUEHRT_DURCH                 → FUEHRT_AUS
WIRD_BESCHRIEBEN_ALS         → WIRD_BEZEICHNET_ALS
```

Passive constructions preserve direction. A sentence of the form `X wurde von Y entwickelt` (“X was developed by Y”) becomes `Y --ENTWICKELT--> X` or its explicit inverse `X --WIRD_ENTWICKELT_VON--> Y`.

Since 1.4.6 NSS checks which term names the other. In this pattern the name following `als` (“as”) is the object.

```text
Diese Systeme werden als Supercomputer bezeichnet.

Systeme --WIRD_BEZEICHNET_ALS--> Supercomputer       correct
Supercomputer --WIRD_BEZEICHNET_ALS--> Systeme       automatically blocked
```

Since 1.4.7 NSS distinguishes the role of an object from the purpose for which someone uses it.

```text
Gras wird als Tierfutter verwendet.
Gras --DIENT_ALS--> Tierfutter

Grassilage wird bei der Produktion von Biogas eingesetzt.
Grassilage --WIRD_VERWENDET_FUER--> Produktion von Biogas
```

A modal verb qualifies the predicate it belongs to. Here the roof covering is explicit. Only the choice of a green roof is optional.

```text
Gras wird zur Dachabdeckung verwendet, die auch als Dachbegrünung erfolgen kann.
Gras --WIRD_VERWENDET_FUER--> Dachabdeckung
```

The phrase `Gras kann als Tierfutter verwendet werden` describes a possibility. It cannot establish unconditional use. NSS maps membership variants such as `GEHOERT_ZU` to `IST_ZUGEORDNET_ZU`. Unclear direction requires manual review.

Since 1.4.8 NSS recognizes more explicit statements of membership and classification.

```text
Gräser gehören zur Gruppe der Pflanzen.
Gräser --IST_ZUGEORDNET_ZU--> Gruppe der Pflanzen

Alle Getreide sind Süßgräser.
Getreide --UNTERART_VON--> Süßgräser

Sauergräser werden oft einfach Gräser genannt.
Sauergräser --WIRD_BEZEICHNET_ALS--> Gräser
```

For `IST_ZUGEORDNET_ZU` the subject and object must match the corresponding sides of `gehört zu` (“belongs to”). A similar singular form or a term from the next clause is insufficient. NSS can also recognize a role expressed with a linking verb.

```text
Gras ist Lebensgrundlage vieler Tiere.
Gras --DIENT_ALS--> Lebensgrundlage vieler Tiere
```

`Heu kann als Tiereinstreu genutzt werden` says that hay *can* be used as bedding. Since the catalog has no corresponding relation for this possibility, NSS rejects the unconditional candidate during validation.

Since 1.4.9 NSS checks whether terms merely occur close together in the text. A list following a colon cannot automatically inherit the name given in its introduction.

```text
Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:
Riedgräser ...

Riedgräser --WIRD_BEZEICHNET_ALS--> Sauergräser    blocked
```

The reflexive phrase `Erosionsverhalten änderte sich` describes a change without a directed object. NSS rejects a link such as `Erosionsverhalten --AENDERT_SICH_STARK--> Gräser`. It removes purely grammatical articles from names and prefers an explicit claim over a reconstructed paraphrase of the same evidence.

Since 1.4.10 NSS checks that a triple preserves grammatical roles and qualifications.

```text
Lateritboden speichert kaum Nährstoffe.
Lateritboden --SPEICHERT--> Nährstoffe                 blocked

Leistungen der Forstwirtschaft ermöglichen Waldwege.
Forstwirtschaft --ERMOEGLICHT--> Waldwege              blocked

Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen.
schwere Maschinen --VERURSACHT--> Bodenverdichtungen   zulässig
```

The schema cannot express `kaum` (“hardly”) without losing meaning, so NSS blocks the stronger claim. In the second sentence the entire phrase `Leistungen der Forstwirtschaft` is the subject. The owner of those services cannot take its place. In the third sentence `können` (“can”) applies only to the second predicate.

Common unambiguous variants map to existing relations.

```text
Waldform heißt Miombo.                  → WIRD_BEZEICHNET_ALS
Bäume wachsen in Wäldern.               → TRITT_AUF_IN
Vegetation wird von Nadelholz dominiert.→ WIRD_GEPRAEGT_VON
Wind übt Einfluss auf Wald aus.         → BEEINFLUSST
```

When the antecedent of a pronoun is unambiguous, the review file retains both consecutive sentences as evidence.

```text
Der Apple II war ein früher Heimcomputer. Er speicherte Programme auf Disketten.

Apple II --SPEICHERT--> Programme
```

If the previous sentence fails to identify a unique antecedent, NSS blocks the candidate or asks for manual review.

NSS 1.4 sends prevalidated claims to the second review in batches of at most eight. Each lookup returns exact node or alias matches, the same directed edge and up to eight strongly connected neighboring edges. The first extraction runs independently. NSS logs and rejects candidates blocked by rules. For a proposed relation, the model checks source fidelity but can only advise. Every technically valid proposal requires an explicit decision. After an interruption, repeat the same command. Until a complete review exists, NSS resumes from the local checkpoint and reuses finished chunks.

### Reuse an existing review or start a fresh analysis

When a complete review matches the source, content and analyzer version, the same command immediately returns the existing review and skips the Ollama call.

```text
NSS ingestion review_reused: 117 candidates not saved, review required
  Review file: ...\<job-id>.review.json
  Existing review reused: yes (no new Ollama analysis)
```

Use `--force` to request a fresh model run deliberately.

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review --force
```

The next job ID ends in `-r2`, then `-r3` and so on. The original file and its decisions stay intact.

### Check coverage of sentences missed during extraction

After extraction NSS checks for complete sentences with a strong relation signal and no candidate at all. It retries those sentences once. Every new candidate must still pass the normal checks.

```text
Chunk 9/12: checking coverage for 1 missed source claim
...
Coverage check: 1 source sentence in 1 targeted follow-up run
```

The JSON report uses `coverage_sentence_count` and `coverage_retry_count` for these counters.

A conflict with memory, a possible alias or an ambiguous match prevents automatic approval. For comparison you can disable just the memory lookup.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --auto-review --review --no-memory-context
```

Example of the final memory comparison

```text
Memory comparison: 8 comparison disabled
```

Recheck an existing review with the current rules and skip the original extraction.

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

```text
Re-review <new-job-id>: <pending> pending / <total> total
  New extractions: 0
  Review file: ...\ingestion\<new-job-id>.review.json
  Re-review time: 00:04:12.345 (252.345 seconds)
```

This example shows an actual NSS 1.4.15 control run on a review of a text about mountains.

```text
Re-review <job-id>: 0 pending / 128 total
  New extractions: 0
  Re-review time: 00:00:39.591 (39.591 seconds)
```

NSS automatically accepted 14 claims and rejected 114. The ID in this example is local to the test machine. Use your own job ID.

Rechecking leaves the original review and `knowledge.db` unchanged.

- **Source integrity.** Since 1.4.5 NSS rereads the file and compares the SHA-256 hash. A missing or changed file stops the recheck. Run a fresh analysis. NSS can repair older excerpts containing `...` only if exactly one original sentence matches. Ambiguous excerpts remain blocked.
- **Incomplete responses.** After three incomplete replies, NSS leaves the candidate open for manual review, continues the run and reports the count in the summary. It retries even syntactically valid JSON when Ollama reports that the token limit was reached.
- **Inconsistent replies.** Since 1.4.15 NSS retries a candidate separately once if the verdict conflicts with the explanation or the explanation ends mid-sentence. A second inconsistent answer leaves the candidate open.
- **Original evidence.** A shorter quotation or paraphrase from the second model cannot replace verified evidence. The diagnostic flag `reviewer_evidence_quote_ignored: true` records this. The deterministic check still applies.
- **Reuse.** Jobs with manual decisions require `--pending-only`. An identical request reuses the derived review. When you see `Existing review reused: yes`, the runtime covers loading that file only.

Since 1.4.29 you can limit the recheck to open candidates.

```powershell
.\scripts\analyze.ps1 review recheck <job-id> --pending-only `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Example output

```text
Re-review <new-job-id>: 3 pending / 20 total
  New extractions: 0
  Previous decisions retained: 12
  Restored from original evidence: 2 candidates
  Review file: .../<new-job-id>.review.json
```

The new review retains all prior decisions, including manual ones. Only open candidates go back to the model. A change to the set of open items produces a new result. The original job and database stay intact. All accepted claims must still pass the final audit before learning.

NSS restores a detail only when the text directly supports it. For example, “Der Widerstand beträgt bei 20 °C etwa 12 Ohm” gives `Widerstand bei 20 °C --BETRAEGT--> etwa 12 Ohm`. Review shows each change before and after. JSON lists `source_repairs` and summarizes them in `source_repaired_count`. NSS cannot infer missing measurement scales, ambiguous references or new relation meanings. See [1.4.29 examples](release-1.4.29.en.md).

Other details NSS can recover from unambiguous evidence

```text
Before: Werte über 7 --WIRD_BEZEICHNET_ALS--> alkalisch beziehungsweise basisch
After: pH-Werte über 7 --WIRD_BEZEICHNET_ALS--> alkalisch beziehungsweise basisch

Before: Pumpen --ERHOEHT--> Druck
After: Pumpen --ERHOEHT--> Druck des Wassers
```

In the first example the immediately preceding sentence must name exactly one measurement scale. In the second the sentence must state which owner the two properties share. The review displays the full evidence.

For a possible use, no extra option is necessary. A sentence saying that activated carbon can serve as a filter can yield this candidate.

```text
Aktivkohle --KANN_DIENEN_ALS--> Filter
```

The modality remains `possible`. This leaves actual use unconfirmed. NSS can recover this simple wording from the text and send it through the usual second review. “Das Material kann als Filter eingesetzt werden” remains open if the text fails to identify the material. Rechecking processes existing candidates only. Run a new analysis to find an entirely missed sentence. A new extraction version receives its own job ID.

The final line shows elapsed time from a monotonic clock. JSON exposes `runtime_seconds` and `runtime_display`. When you resume a run, the timer covers only the current invocation.

### Independent final audit before saving

The audit has two approval paths.

- Standard model review requires a positive, consistent verdict with no error codes and a score at or above the configured threshold (default `0.98`).
- The full evidence check requires a positive verdict of at least `0.95` **and** a complete sentence pattern verified again against the original evidence. This path applies only to narrowly defined patterns, including passive role lists, named properties, directly resolved causes of properties, complete formation and influence clauses and fully verified structured details. All source and meaning checks still apply.

Example output for the second path

```text
Final audit <job-id>: 34 passed, 0 reopened
  Approved after full evidence verification: 5 (positive model verdict at 0.95 or higher, score unchanged)
```

A model score is not a measured probability of correctness. NSS keeps the original value. In JSON, `quality_audit.acceptance_basis` distinguishes `model_threshold` from `literal_witness`. Check `model_decision` for the original verdict and `literal_witness` for the rule and quotation. `literal_acceptance_count` counts approvals through this path. Conflicting reasons, `review`, `reject`, error codes or scores below `0.95` rule it out.

The following examples show additional patterns that require complete sentences.

```text
Source: Wärme entsteht durch Reibung.
Reibung --VERURSACHT--> Wärme
literal_witness.rule: explicit_formation_clause

Source: Die Drehzahl des Motors beeinflusst die Leistung der Pumpe.
Drehzahl des Motors --BEEINFLUSST--> Leistung der Pumpe
literal_witness.rule: explicit_influence_clause

Source: Sensoren sind Bauteile. Ihre Empfindlichkeit wird von Temperatur beeinflusst.
Temperatur --BEEINFLUSST--> Empfindlichkeit der Sensoren
literal_witness.rule: adjacent_owned_property

Source: Das Labor verwendet sterile Instrumente.
Labor --VERWENDET--> sterile Instrumente
literal_witness.rule: complete_used_object

Source: Der Speicher gibt Wasser frei und nimmt es wieder auf.
Speicher --NIMMT_AUF--> Wasser
literal_witness.rule: explicit_return_uptake
```

Each term must match in full. The second sentence cannot justify `Motor --BEEINFLUSST--> Pumpe`. Additional conditions, modality, negation or further clauses fall outside these narrow patterns.

The third example retains the owner of the property. NSS can also check `Empfindlichkeit der Sensoren --WIRD_BEEINFLUSST_VON--> Temperatur`. The original excerpt must be unambiguous. See [Affected properties](qualified-claims.en.md#alternative-materials-and-affected-properties).

The fourth example preserves `sterile`. NSS can expand a shortened candidate containing only `Instrumente` if the original wording is unambiguous. See [Descriptions of objects](qualified-claims.en.md#descriptions-of-objects-used-and-alternative-locations).

In the last example `concept` is a storage type. It makes no claim about scientific classification. If the sole objection is a recognized misunderstanding of that label, NSS can recheck it once. Look for `storage_type_label_misread` under `quality_audit.structure_recheck`. Another negative verdict leaves the claim open. See [References and explicit associations](qualified-claims.en.md#unambiguous-references-and-explicit-associations).

Starting with audit prompt v28, the model receives the claim and original evidence without storage types or earlier extraction scores. NSS retains those fields internally and in the review. A negative verdict or a score below the applicable threshold still blocks approval.

For recognized misunderstandings involving multiple actions or explicitly linked terms, `quality_audit.structure_recheck` also contains `source_structure` with unchanged source fragments. Each candidate gets at most one independent recheck. A `pass` with error codes leaves the claim open. Since v30 the requested output schema prevents that combination. The model must express genuine objections as `review` or `reject`.

Audit v31 added the complete pattern `explicit_requirement_clause` for simple requirements.

```text
Source: Der Betrieb benötigt Strom und Wasser.
Candidates under review:
  Betrieb --BENOETIGT--> Strom
  Betrieb --BENOETIGT--> Wasser
```

These candidates can pass with a consistent positive verdict of at least `0.95` and full verification of the pattern. NSS preserves the model score. Alternatives such as “electricity or water”, quantities, conditions and ambiguous references fall outside this rule. The general threshold remains `0.98`. After approval, see `quality_audit.literal_witness.rule`. No extra command is necessary.

Set a stricter audit threshold to disable the special approval path.

```powershell
.\scripts\analyze.ps1 review audit <job-id> --auto-review-threshold 0.99
```

In that case even a positive verdict of `0.95` with verbatim source evidence remains open.

You may also see the following line for explicit possible uses or restored references to a measurement scale or property owner.

```text
Final audit: rechecked the literal evidence for <candidate-id> once
```

A positive result fell short of the threshold and did not qualify for full evidence approval. The additional reading still uses the general threshold, normally `0.98`. Remaining concerns reopen the claim. JSON retains both replies under `quality_audit.literal_recheck` and reports `literal_recheck_count` in the summary. No extra option is necessary.

Since NSS 1.4.29 every completed Ollama review needs a final audit after manual decisions and before the atomic commit.

If the explanation contradicts specific fields, NSS can run one independent recheck automatically. Look for the following line.

```text
  Candidate structure independently rechecked: 2 (at most once per claim)
```

For example, the model may report that a relation is reversed or a quantity appears inside a node name even though the fields match the full quotation. Additional errors rule out this path. The new response must meet the approval criteria. Both replies appear under `quality_audit.structure_recheck`. Errors or renewed objections leave the item open. The count measures rechecks, regardless of how many claims they cleared.

A direct call with `--analyzer ollama --commit` that finds claims also creates a review first (`review_required`, exit code 2). Use `review commit` after the audit passes to save the batch.

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

```text
Final audit <job-id>: 18 passed, 2 reopened
  Flagged by quality rules: 1
  Flagged by the local model: 1
  Newly added for review after coverage check: 2
  Flagged claims are pending again. Edit or reject them.
  Final audit time: 00:00:41.237 (41.237 seconds)
```

Fixed rules check for missing conditions, quantities or qualifications, incomplete comparisons, reversed grammatical roles, confusion between a part and the whole, a state and a location, or a substance and a molecule, and unsuitable node names. The local model then checks only the remaining candidates. `evidence_quote` supplies the evidence. The larger `source_context` can resolve an explicit reference in that quotation. It cannot supply an extra claim from a neighboring sentence.

These checks also run before automatic acceptance. A known loss of meaning leaves the claim open even with a high model score. The audit repeats the checks after manual edits. Approval applies only to the current audit version and the exact evidence examined.

The audit reopens only flagged claims. Previously rejected items and claims that passed keep their decisions. Run the audit again after any edit or new decision. Otherwise `review commit` blocks the write because the audit is out of date.

For each reopened item the interactive menu displays the reason, machine-readable codes and a suggested correction, such as retaining a measurement condition or replacing a sentence fragment with a standalone term. The suggestion leaves the candidate unchanged.

Example of a successful audit

```text
Final audit <job-id>: 20 passed, 0 reopened
  Final audit passed. Atomic commit is available.
```

Save the reviewed claims in one transaction.

```powershell
.\scripts\analyze.ps1 review commit <job-id> --source-reliability 0.85
```

NSS retries sentences with no candidate. A new claim that passes technical evidence checks and has no match in the job appears as an open `coverage_gap`. Decide or reject it, then run the audit again.

List pending jobs and continue in the interactive menu.

```powershell
.\scripts\analyze.ps1 review list
.\scripts\analyze.ps1 review
```

```text
NSS 1.4.29 – source-based learning review

[1] C:\wissen\feuer.txt · 3 pending / 3 total
Select a job or Q:
```

The menu asks whether the displayed passage supports the exact subject, relation and object. You can answer that question without knowing whether the claim is universally true. NSS records the claim as evidence from that source. Source reliability and independent supporting or conflicting evidence determine its strength.

The menu offers the following choices, depending on the candidate.

```text
Does the evidence support this exact subject, relation and object?
[1] Yes, supported – accept provisionally
[2] Unclear or needs expertise – do not learn
[3] Edit  [4] Incorrect or reversed – reject
[5] Later  [Q] Quit
```

Map an unfamiliar relation to an existing one if their meanings match. Approving a new relation needs a separate global confirmation and changes the catalog immediately. The corresponding claim still awaits import. The other decisions stay in the review file. Once every item has a decision, an Ollama job must pass the final audit before NSS asks for source reliability and confirmation to save the batch.

Enter source reliability as a decimal with a period. It describes the source as a whole. Extraction confidence measures how reliably the analyzer captured one particular claim.

```text
1.00       verified primary source or official measurements
0.90–0.95  highly reliable scientific or official specialist source
0.80–0.89  reputable secondary source or edited encyclopedia
0.60–0.79  plausible source with limited editorial review
0.30–0.59  unclear, opinion-based or weakly supported source
0.00–0.29  unreliable source or test data
```

For example, `0.85` is a suggested starting point for an edited encyclopedia such as Wikipedia.

### Decide on proposed relations in groups

NSS groups open proposals by relation name.

```powershell
.\scripts\analyze.ps1 review groups <job-id>
```

Example output

```text
Pending relation groups: 2 (7 candidates)
  KOOPERIERT_MIT  count=5  Similar spelling only: KORRELIERT_MIT, VERBUNDEN_MIT
  SPEICHERT       count=2
```

Suggestions are ranked by spelling alone. The interactive menu has no default mapping. Enter a target to see its complete meaning, then confirm again. In particular, similar spelling cannot justify mapping `KOOPERIERT_MIT` (“cooperates with”) to `KORRELIERT_MIT` (“correlates with”).

Map all candidates in a group to an existing relation.

```powershell
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map `
  --relation VERBUNDEN_MIT
```

```text
Review <job-id>: 78 pending / 748 total
Relation group KOOPERIERT_MIT → VERBUNDEN_MIT: decisions recorded for 5 candidates.
```

Reject a group with `--action reject --reason "..."`. To approve a new relation use `--action approve-new` with `--relation`, `--family`, `--base` and `--description`. NSS validates every affected claim before changing the group. One failure leaves the group intact.

The interactive menu offers group review before individual decisions and shows up to three examples per relation. If a group mixes meanings, skip it and inspect the items individually later.

You can also automate the same steps and request JSON.

```powershell
.\scripts\analyze.ps1 review show <job-id> --json
.\scripts\analyze.ps1 review groups <job-id> --json
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action reject --reason "Relation ist nicht belegt" --json
.\scripts\analyze.ps1 review decide <job-id> c0001-claim-0001 `
  --action accept --json
.\scripts\analyze.ps1 review decide <job-id> c0001-relation-0001 `
  --action map --relation VERURSACHT --json
.\scripts\analyze.ps1 review decide <job-id> c0001-rejected-0001 `
  --action reject --reason "nicht ausreichend belegt" --json
.\scripts\analyze.ps1 review commit <job-id> `
  --source-reliability 0.85 --json
```

With `edit` you can change `--subject-name`, `--relation`, `--object-name`, `--stance` and `--confidence`. For `approve-new` also provide `--family`, `--base` and `--description`. Optional fields include `--modality`, `--polarity`, `--relation-direction`, `--inverse` and `--transitive`. Use `review list --all` to include completed jobs. Repeating `review commit` is idempotent.

For a custom relation, `positive` asserts the relation and `negative` denies its positive base. Polarity describes the meaning of the relation. It says nothing about whether an outcome is desirable.

```text
Heizung --BEEINFLUSST--> Raumtemperatur
Polarity: positive, Base: BEEINFLUSST

Heizung --BEEINFLUSST_NICHT--> Außentemperatur
Polarity: negative, Base: BEEINFLUSST
```

For a negative relation set `--base` to an existing positive relation. Write a description of at least twelve characters and two words. `directed` links subject to object. `symmetric` applies in both directions.

Example of a negative custom relation without the interactive menu

```powershell
.\scripts\analyze.ps1 review decide-group <job-id> BEEINFLUSST_NICHT `
  --action approve-new `
  --relation BEEINFLUSST_NICHT `
  --family influence `
  --base BEEINFLUSST `
  --description "Verneint einen allgemeinen Einfluss" `
  --polarity negative `
  --relation-direction directed
```

Example output

```text
Relation group BEEINFLUSST_NICHT → BEEINFLUSST_NICHT: 1 candidate decided.
```

### Roll back a completed review

Start by checking whether the original learning report still matches the database exactly.

```powershell
.\scripts\analyze.ps1 review rollback <job-id>
```

Example output

```text
Rollback preview: 71 evidence records, 63 new edges, 66 new nodes
8 existing edges recalculated.
No changes saved. Repeat with --commit to apply the rollback.
```

Only the second command changes the database.

```powershell
.\scripts\analyze.ps1 review rollback <job-id> --commit
```

Example output

```text
Rolled back: 71 evidence records, 63 new edges, 66 new nodes;
8 existing edges recalculated.
Backup: ...\ingestion\backups\knowledge-before-review-rollback-....db
```

Before committing, NSS creates a SQLite backup. The core compares the source ID, information item, evidence count and original counts of new nodes and edges. A single mismatch, such as new evidence on one of those edges, stops the entire operation. After success the job is `rolled_back`. Repeating the operation has no additional effect.

Reject all candidates already blocked by validation rules in one step. The review retains each decision. Use `skip` to reopen an item.

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

Discarding a job retains its history and marks it as `discarded`.

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu importiert"
```

Limit the display and interactive menu to one category.

```powershell
.\scripts\analyze.ps1 review show <job-id> --category claim
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

Available Ollama options

```text
--ollama-url URL           Default: http://127.0.0.1:11434
--ollama-model NAME        Default: qwen3.5:9b
--ollama-review-model NAME Optional model for the second review
--ollama-timeout SECONDS   Default: 180 per chunk
--auto-review              Decide clear cases locally. Requires --review
--auto-review-threshold N  Minimum confidence for review. Default: 0.98
--no-memory-context        Disable concept hints and comparison for A/B tests
--chunk-size CHARACTERS    Default: 2400. Keep list entries intact
--source-reliability 0..1  Required when using Ollama with --commit
--review                   Queue all candidates for manual review
--commit                   Save a fully validated batch directly
```

Unknown relations or rejected claims give the status `review_required`. NSS blocks the entire batch. An attempted commit exits with code `2` and writes a compact `.review.json` file to the NSS ingestion directory.

Existing automation can still use `--commit` directly. Any review requirement blocks the whole batch. For supervised learning use `--review`.

The environment variables are `NSS_OLLAMA_URL`, `NSS_OLLAMA_MODEL`, `NSS_OLLAMA_REVIEW_MODEL`, `NSS_OLLAMA_TIMEOUT` and `NSS_AUTO_REVIEW_THRESHOLD`. Read about [Ollama setup and privacy](architecture-1.1.en.md), [manual decisions](architecture-1.2.en.md), [automatic review](architecture-1.3.en.md) and [memory comparison](architecture-1.4.en.md). The [release notes](README.md) cover each change, including [rechecks](release-1.4.1.en.md), [group decisions](release-1.4.2.en.md), [rollback](release-1.4.3.en.md), [separate runs and coverage](release-1.4.16.en.md) and [the final audit](release-1.4.29.en.md).

Answer a question from existing knowledge.

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 12
```

Start the MCP server or the visualizer.

```powershell
.\scripts\start-mcp.ps1
.\scripts\start-visualizer.ps1
```

The visualizer normally opens at `http://127.0.0.1:8765`. If the port is busy, check the terminal for the next available address. A compatible running instance can be reused. MCP communicates over standard input and output and is typically launched by the connected client.

## Command help

```powershell
.\build\Release\nss.exe --help
python .\tools\nss_ingest.py text --help
python .\tools\nss_answer.py --help
python .\tools\nss_benchmark.py --help
```

See [Core safeguards](architecture-1.0.en.md) for safety boundaries and [Protocols](api-1.0.en.md) for the fields in each message.

## Edit counts, scope and conditions

`review decide --action edit --qualifiers` accepts a JSON object with `count`, `degree`, `condition`, `frequency`, `subject_quantifier` or `object_quantifier`. This example preserves the word “many” in a claim about desert sands.

```powershell
.\scripts\analyze.ps1 review decide <job-id> <item-id> --action edit `
  --subject-name Wüstensande --relation BESITZT `
  --object-name 'recht gleichmäßige Körnung' --qualifiers '{"subject_quantifier":"many"}'
```

The edited claim reads as follows.

```text
Wüstensande --BESITZT--> recht gleichmäßige Körnung
Claim qualifiers: Subject quantifier: many
```

This keeps the quantifier out of the node name. NSS still checks the source and runs the final audit. See [Claim qualifiers](qualified-claims.en.md) for allowed values, commands and migration notes.
