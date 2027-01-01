# NSS 1.2.1 through 1.4.29 · Manually review claims and new relations

[Deutsch](architecture-1.2.md) · [Documentation](README.md)

NSS 1.2.1 adds a human review step between analysis and storage. The model proposes claims. You can decide which claims to keep in a terminal menu without editing JSON by hand.

## Procedure

```text
Text → analyzer → deterministic checks → review job
                                               │
                   allow / edit / map / reject
                                               │
                      independent final audit (Ollama)
                                               │
                           source reliability + explicit confirmation
                                               │
                                  atomic learning batch → knowledge.db
```

A review job is created with `--review`:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
```

Linux:

```bash
sh scripts/analyze.sh file ./wissen.txt --analyzer ollama --review
```

This step does not change the knowledge database. NSS stores only one versioned review file in the Ingestion directory and outputs its path as well as the Job ID. A shortened output looks like this:

```text
NSS ingestion review_required: 3 candidates not saved, review required
  Review file: .../ingestion/<job-id>.review.json
```

## Review menu

Without further arguments `review` shows all open jobs and lets you select one of them:

```powershell
.\scripts\analyze.ps1 review
```

An already known job can be opened directly:

```powershell
.\scripts\analyze.ps1 review interactive <job-id>
```

For a pre-validated claim, the menu looks like this:

```text
Decision 1 of 3 · c0001-claim-0001
Evidence: “Feuer erzeugt Wärme.”
Feuer --ERZEUGT--> Wärme
Relation meaning: POSITIVE · DIRECTED · modality=asserted · base=ERZEUGT
Does the evidence support this exact subject, relation and object?
[1] Yes, supported – accept provisionally
[2] Unclear or needs expertise – do not learn
[3] Edit  [4] Incorrect or reversed – reject
[5] Later  [Q] Quit
```

- **Yes, supported** takes over the candidate unchanged in the later learning batch.
- **Unclear/technical knowledge needed** does not learn the candidate precautionarily.
- **Edit** lets subject, relation, object, types, stance and confidence change.
- **Wrong or twisted** stores only decision and reason in the review protocol.
- **Later** leaves the point open and continues with the next.
- **Quit** saves previous decisions and leaves the job.

Since 1.4.3, the test scale has been explicitly source-bound. The user does not have to judge whether the claim is generally true. He only checks whether the visible source section really expresses the directed triple. NSS stores an approval as support by this source. First source reliability and further independent confirmation or contradictions change the strength. If the source fidelity is not recognizable without expertise, it must not be advised.

An open order can be continued as often as possible. In the case of an Ollama contract, after the last decision, the independent final audit is necessary. Only a successful current audit releases the atomic learning qualification.

NSS shows a limited surrounding source excerpt next to the exact example. For unknown or locked relation names, similar written existing relations also appear. Since 1.4.3, they are explicitly marked as purely lexical hits, have no default value and do not replace a semantic decision.

Large orders can be edited by category:

```powershell
.\scripts\analyze.ps1 review interactive <job-id> --category claim
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
.\scripts\analyze.ps1 review interactive <job-id> --category rejected_claim
```

The categories are `claim`, `relation_proposal` and `rejected_claim`.

## Unknown relations

An unknown relationship name is not automatically learned. The menu offers:

```text
[1] Map to existing relation  [2] Approve new relation
[3] Edit  [4] Reject  [5] Later  [Q] Quit
```

For example, `MACHT_WARM` is mapped to the already defined relation `ERZEUGT`. A new relationship requires name, family, basic relation, clear description, polarity, modality, direction and a separate confirmation. `positive` means that a relationship is declared. `negative` negates an existing positive base relation. `directed` applies only from subject to object, `symmetric` in both directions. This confirmation is global: it immediately expands the relation catalog for later imports. The concrete claim is not yet learned in `knowledge.db`.

New relations should be short, reusable and directed. A whole text passage like `WURDE_VOR_MEHR_ALS_3000_JAHREN_ENTWICKELT` is not a suitable relation. A general `ENTSTAND_IN` with its own period node is better.

## Identity protection

Manual testing does not mean that all technical limitations are removed. An identity relationship such as `IST`, `IST_EIN` or `GLEICH` still requires an explicit identity signal in the stable learning contract. The review menu deliberately does not generate this signal. An adaptation to

```text
Heizung --IST--> Feuer
```

is therefore rejected. Common connections remain normal relationships:

```text
Feuer   --ERZEUGT--> Wärme
Heizung --ERZEUGT--> Wärme
```

This allows an association over `Wärme` without equalizing both concepts.

## Atomic commit

After all candidates have been allowed or rejected, a Ollama contract will first examine all approved claims again:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Fixed rules control conditions, limitations, comparisons, grammatical roles, substance/molecule boundaries and node names. Thereafter, an independent local call to the model evaluates only those candidates who have passed these rules. Prior knowledge is not a proof here either.

Example with two flagged claims:

```text
Final audit <job-id>: 18 passed, 2 reopened
  Flagged by quality rules: 1
  Flagged by the local model: 1
```

Only these two claims are reopened. After processing or rejection, the audit must run again. A change in a decision automatically invalidates an earlier audit approval.

In addition, the audit searches for interrelated source sentences to which no candidate exists. Only these gaps are extracted again. A technically valid new candidate is added to `coverage_gap` openly and needs the same conscious decision as any other review point. The coverage follow-up learns nothing automatically.

If the audit is passed, NSS asks at the conclusion:

```text
All candidates have a decision.
Learn atomically now? y/N:
Source reliability 0..1:
```

Claims approved at most 500 are stored in a single stable learning batch. If a claim is invalid in the final preliminary test, nothing will be written. If successful, the source, information item, nodes, edges and evidence will be created together. Rejected candidates appear only in the review protocol and never as knowledge.

An order with only rejected candidates can also be completed, but `knowledge.db` will not be changed. A repeated commit of an already completed job delivers the same result and does not learn twice.

Technically blocked candidates can be rejected together after a visible confirmation. Non-interactive is the same step:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

An outdated order is rejected in a controlled manner without erasing its audit data:

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu importiert"
```

The status is then `discarded`. `review list --all` continues to show it.

## Additional analyzer safeguards in 1.2.1

Long sections with line lists are no longer cut to any number of characters. NSS groups complete lines up to the chunk limit and uses 2400 instead of 3500 characters by default. As a result, list hierarchy and exact source excerpts are more frequently preserved.

Pre-validated Ollama claims must also meet the following conditions:

- Subject and object are linguistically anchored in the exact evidence.
- Positive causality must not contradict any explicit negation.
- `VERHINDERT` requires a real prevention or impossibility signal.
- `BESCHREIBT`, `BEEINFLUSST`, `ERZEUGT`, `ERSCHWERT`, `KLASSIFIZIERT`, `MISST`, `ERFASST`, `UNTERSUCHT` and `VERSTOESST_GEGEN` require matching words in the evidence.
- Captions, navigation lines and mere list fragments should not be treated as independent facts.

These rules are allowed to move a good claim for manual processing. You must never automatically learn a technically blocked claim.

## Non-interactive control

The menu steps are also available individually for scripts:

```powershell
.\scripts\analyze.ps1 review list --json
.\scripts\analyze.ps1 review show <job-id> --json
.\scripts\analyze.ps1 review decide <job-id> <item-id> --action accept --json
.\scripts\analyze.ps1 review decide <job-id> <item-id> `
  --action map --relation ERZEUGT --json
.\scripts\analyze.ps1 review decide <job-id> <item-id> `
  --action reject --reason "fachlich nicht belegt" --json
.\scripts\analyze.ps1 review commit <job-id> `
  --source-reliability 0.85 --json
```

The Item ID is stable and comes from `review show`. The actions are `accept`, `map`, `edit`, `approve-new`, `reject` and `skip`. `skip` removes an earlier decision again and reopens the item.

## Location and data protection

Review files are separated from the knowledge database:

```text
Windows: %LOCALAPPDATA%\NSS\ingestion\<job-id>.review.json
Linux:   ${XDG_DATA_HOME:-$HOME/.local/share}/nss/ingestion/<job-id>.review.json
```

`NSS_INGEST_HOME` can overwrite the path. Old `NEUROFS_INGEST_HOME` configurations remain compatible. The review file contains structured candidates, short citations, context sections and decisions limited to 600 characters, but not the complete analysed raw text. It has the identification number `nss-review/1` and is replaced atomically with each decision.

## Relationship to direct commit

NSS 1.2.1 keeps the 1.1 call compatible with `--commit` for existing automations. This path only stores a completely secure batch. Unknown relations or rejected claims continue to block everything. However, he does not have a single selection. If you want to build up knowledge step by step with NSS and control each claim yourself, use `--review` and then `review`.
