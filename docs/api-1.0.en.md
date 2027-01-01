# Learning, retrieval and analyzer protocols

[Deutsch](api-1.0.md) · [Documentation](README.md)

[Current command reference](manual.en.md) · [All MCP tools](manual.en.md#mcp) · [Learning example with Ollama](getting-started.en.md#a)

NSS delegates language processing to an analyzer such as Codex, the local Ollama adapter, a separate AI client or the bundled rule-based analyzer. The analyzer reads the raw text and proposes directed claims. The storage core validates identities, relations, provenance, evidence and transaction boundaries. Later queries can trace a connection back to its source.

## Recommended procedure

```text
Raw text (analyzer only)
        ↓  neurofs-analyzer/1
Typed claims
        ↓  with Ollama: nss-review/1, decisions and final audit
Approved claims
        ↓  neurofs_learning_plan / learn batch
Read-only learning plan
        ↓  explicit confirmation
Atomic commit
        ↓
activate / context / answer / explain
```

The preview and commit use the same core path. The only difference is `--commit`. This means that the same rules of normalization, relations, identity and evidence apply to the preview as for later writing.

## Protocols

| Protocol | Direction | Purpose |
| --- | --- | --- |
| `neurofs-analyzer/1` | NSS → external analyzer | Source excerpt and metadata for claim extraction |
| `neurofs-learn/1` | Client → C++ Core | Source, information entry and maximum 500 claims |
| `nss-learn/2` | Client → C++ Core | Also claims with structured limitations in `qualifiers` |
| `neurofs-learn-report/1` | C++ core → Client | Preview or commit with changes and claim results |
| `nss-learn-rollback-report/1` | C++ core → Client | Validated preview or atomic rollback of a learning object |
| `neurofs-ingest-report/1` | Analyzer orchestrator → Client | Multi-part analysis task, chunk status and learning reports |
| `nss-review/1` | local review memory | Candidates, problems and human choices before learning |
| `nss-review-progress/1` | temporary local memory | finished analysis sections up to full review file |
| `neurofs-answer/1` | Response layer → Client | Direct evidence and separate indirect associations |
| `neurofs-context/1` | Response layer → AI client | Compact context package with Confidence, Evidence and Paths |

New optional fields may be added within a protocol version. Existing fields retain type and meaning. An incompatible change requires a new version number. An unknown input protocol is rejected.

`nss-review/1` is not a Core-Wire protocol and is not transmitted over MCP. It is the local, reusable file format of the NSS-1.2 check menu. Only upon completion does the Python bridge translate the approved claims into a learning plan. If a claim contains the field `qualifiers`, it selects `nss-learn/2`. Without this field `neurofs-learn/1` remains valid. The [Examples of qualified claims](qualified-claims.en.md) show the format.

`nss-review-progress/1` is an internal, job ID, contentshash, analyzer ID, and sectional number intermediate. It contains the already normalized results of finished main sections, but not a complete raw text. After the successful writing of `nss-review/1` it is removed. Clients do not need to create this temporary format themselves.

## Built-in Ollama adapter in 1.1

The Ollama adapter is an implementation before the same stable protocols. It sends each section to `/api/chat`, requests a structured response and then passes the claims to the existing validation.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --json
```

Shortened sample output:

```json
{
  "protocol": "neurofs-ingest-report/1",
  "status": "preview",
  "analyzer_id": "ollama:nss-ollama-de-v21:http://127.0.0.1:11434:qwen3.5:9b",
  "proposed_claims": 3
}
```

There is no new protocol and no new write permission. Without `--commit`, the database remains unchanged. Details are given in [`architecture-1.1.en.md`](architecture-1.1.en.md).

## Automatic preliminary review and memory comparison in 1.4

`--auto-review` adds optional counters and metadata to the same stable files and reports. It does not introduce a new core protocol and no new write permission.

The test model shall only receive pre-validated claims in packages of not more than eight. NSS 1.4 adds an internal `nss-memory-context/1` object to each candidate. It contains only read-only nodes/alias hits, exact edges, evidence counts and at most eight neighboring edges. The constrained result was `candidate_id`, `decision`, `evidence_quote`, `review_confidence` and `reason`, supplemented by `memory_classification` and `memory_reason`. Blocked by validation, candidates bypass this model call. Since NSS 1.4.2 the second review also receives deterministically valid proposed relations. Your answer is only a hint for the manual group decision and cannot automatically accept or reject the proposal.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --auto-review --review --json
```

Shortened sample output:

```json
{
  "protocol": "neurofs-ingest-report/1",
  "status": "review_required",
  "auto_accepted_count": 8,
  "auto_rejected_count": 2,
  "manual_review_count": 2,
  "review_item_count": 12,
  "coverage_sentence_count": 1,
  "coverage_retry_count": 1,
  "memory_comparison_counts": {
    "new": 4,
    "supports_existing": 3,
    "contradicts_existing": 1,
    "related_existing": 2,
    "possible_alias": 1,
    "unclear": 1
  },
  "runtime_seconds": 877.482,
  "runtime_display": "00:14:37.482"
}
```

`runtime_seconds` measures the current CLI call with a monotonous clock. `runtime_display` represents the same value as `HH:MM:SS.mmm`. For a job continued from an intermediate position, the time of previous calls is not added.

NSS 1.4.16 complements two optional cover counters. `coverage_sentence_count` refers to complete source sentences with strong relationship signal, for which the first pass had not produced a candidate. `coverage_retry_count` counts the specific follow-up runs performed for this purpose. This only gives the sentences a second extraction opportunity. All validations remain unchanged.

NSS 1.4.17 does not supplement any new reporting fields. Before extraction, the adapter can determine up to 24 canonical concept names as internal write instructions if their complete word sequence occurs in the current source section. These references are not part of the public protocol nor are they evidence. `--no-memory-context` switches off these instructions for an A/B test in addition to the downstream memory check.

NSS 1.4.18 also does not supplement any reporting fields. Passive absorption, relative designations and article-dependent German adjective forms are normalized or rejected within the existing technical candidate examination. Analyzer, review and learning protocol remain compatible.

NSS 1.4.19 also does not supplement any reporting fields. The extended passive, grammatical role, entry verb and node grammatical tests run within the existing screening. The public protocols remain unchanged.

NSS 1.4.20 also does not supplement any reporting fields. A blocked grammatical role error may include the same source sentence once in the already existing cover run. `coverage_sentence_count` and `coverage_retry_count` continue to record this follow-up run without modifying the protocol.

NSS 1.4.21 internally limits the role-related subset of a follow-up to two source sentences per section. The existing cover counters retain their importance. Clients do not need to adapt.

NSS 1.4.22 also does not supplement any reporting fields. The review of coherent source phrases, multi-part adjective forms and original enumeration identity runs exclusively within the existing screening and local second review. The public protocols remain unchanged.

NSS 1.4.25 also does not supplement any reporting fields. Fixed short forms and separated location additions use the existing fields `normalized_subject_name_from` and `normalized_object_name_from` respectively. The additional `0.95`-approvals and consistency repetitions remain completely in the existing `auto_review` object.

NSS 1.4.26 also does not supplement any reporting fields. New canonical relations use the existing claim structure. As in the past, evidence-bound transformation may contain `mapped_relation_from`, for example `REICHT_BIS_NACH → ERREICHT` or `ERHOEHT → ERHOEHT_SICH_UM`. Automatic approvals from `0.95` continue to use `threshold_override: "explicit_literal_binding"`.

NSS 1.4.27 also does not supplement any reporting fields and does not modify any public protocol. If a claim requests the generic type `concept` and exists exactly an eponymous special node, `subject.type` and `object.type` respectively show in the learning report its actually reused type. For several canonical hits, no learning report is committed. The batch breaks off atomically as identity ambiguity. In the local review, the existing `auto_review.automatic_guard` field contains the reference to the affected node IDs and types.

NSS 1.4.24 also did not supplement any reporting fields. Grammatical roles, scattering mechanisms and passive measurement formulations are checked or canonized before the existing review output. The additional safe `0.95`-approvals for `UNTERSUCHT` and `WIRD_BEZEICHNET_ALS` continue to use the existing `auto_review` and `threshold_override` fields.

The rules of NSS 1.4.23 are preserved. Clamp phrases, relationship illustrations and additional narrowly defined approvals use existing claims and `auto_review` structures. For an approval below the global threshold, `threshold_override` contains depending on case `explicit_literal_binding`, `explicit_duration` or `explicit_causative_clause`.

If an existing review file is reused without `--force`, report `status: "review_reused"` and `existing_review_reused: true`. There is no Analyzer call. A forced rerun uses a new `job_id` with Suffix `-r2`, `-r3` etc., so older `nss-review/1` documents are preserved. These optional report fields do not change the protocol version.

Since NSS 1.4.4, `review_item_count`, `auto_accepted_count`, `auto_rejected_count` and `manual_review_count` are from the actually written, deduplicated review file. The optional `pipeline_counts_before_final_review` are pure diagnostic values before this last merge step. Clients always use the public end counters for decisions.

Automatically accepted candidates continue to have the same claim structure. Before adoption, 1.4.4 additionally requires a built-in deterministic rule of proof. Runtime and custom relations remain valid in the stable protocol, but are not automatically accepted unattended. In case of a unique local pronoun resolution, `evidence_quote` may contain several immediately consecutive original sentences. The section remains true to the word and limited to 600 characters.

In `nss-review/1`, decided items have an existing `decision` object with `automatic: true`. The candidate metadata includes model, prompt version, verification security, justification, candidate ID, memory classification and the limited memory section used. NSS 1.4.2 adds `candidate_kind` to the distinction of claims and relational proposals. In the narrowly defined approval of an explicit structural list, `threshold_override: "explicit_structural_enumeration"` is also included in the metadata. Older clients can ignore optional fields they do not recognize. Details are given in [`architecture-1.4.en.md`](architecture-1.4.en.md).

NSS 1.4.12 complements the equally narrowly defined marking `threshold_override: "explicit_literal_binding"`. It is valid for literally and precisely bound claims, which have passed all deterministic tests. Since NSS 1.4.14, this exception includes `DIENT_ZU` and `HAT_VORRANG_VOR` as well as `VERHINDERT`. A security of at least `0.95` is sufficient for the automatic review. All normal automatic approvals retain the global default value `0.98`.

A statement of origin as clearly bound as `X entsteht durch Y` can be approved since NSS 1.4.14 with `threshold_override: "explicit_formation_cause"` from `0.95`. This exception does not override the existing direction, role, modality and evidence check.

NSS 1.4.13 does not change the review protocol. If a universal determinator is removed from a model candidate, the claim for traceability may contain the optional field `normalized_subject_name_from` or `normalized_object_name_from`. Example

```json
{
  "subject_name": "Gebirgstypen",
  "normalized_subject_name_from": "Alle Gebirgstypen"
}
```

The developmental normalization can contain analogous `reversed_relation_from` and `mapped_relation_from`. Older clients may continue to ignore these optional diagnostic fields.

If `decision` and `reason` contradict the local second review, NSS will ask this candidate again separately. The result can contain the optional diagnostic fields `consistency_retry: true` and `previous_decision` in the `auto_review` object. If the repetition fails technically, an additional `consistency_retry_error` can be set. If the answer remains contradictory in terms of content, the candidate is not automatically accepted but remains open for manual decision.

NSS 1.4.15 also uses the same fields when a justification ends in the middle of the sentence. Report Ollama `done_reason: "length"`, even a syntactically valid JSON object is considered incomplete and repeated with a larger output limit. After exhausted repetitions, the candidate remains open via existing fields `verifier_fallback` and `verifier_error`. This does not change the protocol structure.

The optional Boolean diagnostic field `reviewer_evidence_quote_ignored` has been showing since NSS 1.4.15 that the second review paraphrased or shortened the already accurately validated evidence. NSS then retains the original, literal proof. This does not alter the subject, relation, object and decision.

In a proposed relation NSS additionally sets `advisory_only: true` as well as `verifier_decision` and `verifier_reason`. The effective `decision` always remains `review` until a person assigns, releases, edits or rejects the group.

NSS 1.4.1 complements local CLI operation `review recheck`. It creates a new job from an previously unedited `nss-review/1` document. The original remains unchanged. There are no extraction requests:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> --json
```

```json
{
  "extraction_requests": 0,
  "reused": false,
  "review_path": ".../<neue-job-id>.review.json",
  "review": {
    "job_id": "<neue-job-id>",
    "pending_count": 70
  }
}
```

The derived document also contains `parent_job_id` and an `recheck` object with date, reviewer ID and `extraction_requests: 0`. An identical call can respond with `reused: true` and then does not generate another Ollama request.

At `source.kind: "file"` NSS 1.4.5 `source.locator` reloads again and demands that `sha256` of the complete text continue to correspond to `content_hash`. New review files also carry the optional source fields `source.maximum_chunk_size` and `source.chunk_count`. They do not change the protocol and may be ignored by older clients. An automatically accepted evidence must appear as an unchanged section in the verified source text. Old discharge evidence may only be replaced by exactly one unique original set.

NSS 1.4.2 complements machine-readable relations groups. `review groups` provides for each open proposed relation names number, item IDs, assignment suggestions and maximum three examples:

```powershell
.\scripts\analyze.ps1 review groups <job-id> --json
```

```json
{
  "groups": [
    {
      "relation": "KOOPERIERT_MIT",
      "count": 5,
      "item_ids": ["c0002-relation-0001", "c0002-relation-0002"],
      "suggested_relations": ["KORRELIERT_MIT", "VERBUNDEN_MIT"],
      "suggestion_basis": "lexical_only",
      "examples": [
        {
          "subject_name": "Klimatologie",
          "object_name": "Physik",
          "evidence_quote": "..."
        }
      ]
    }
  ]
}
```

A non-interactive group decision uses `review decide-group`. It supplies, among others, `group_relation`, `action`, `target_relation`, `changed_count` and the actually decided `item_ids`. In case of an invalid assignment, no item of the group will be changed.

```powershell
\.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map --relation VERBUNDEN_MIT --json
```

The eligible actions are `map`, `approve-new` and `reject`. `map` requires `--relation`. A complete controlled relationship definition must be provided at `approve-new`. The interactive interface checks this information gradually.

`suggestion_basis: "lexical_only"` is a security limit: proposals are based only on similarity of relation names. They are not semantic recommendations and must not automatically be treated as equivalent.

## Review rollback report in 1.4.3

A completed review can first be checked without write access:

```powershell
.\scripts\analyze.ps1 review rollback <job-id> --json
```

Shortened sample output:

```json
{
  "rollback": {
    "protocol": "nss-learn-rollback-report/1",
    "information_item_id": 32,
    "source_id": 10,
    "can_commit": true,
    "committed": false,
    "evidence_removed": 71,
    "edges_removed": 63,
    "edges_recomputed": 8,
    "nodes_removed": 66,
    "source_removed": true,
    "relations_removed": ["BEEINFLUSST_NICHT"],
    "relations_retained": [],
    "backup": null
  }
}
```

With `--commit`, an SQLite backup is generated automatically before the Core transaction. After that the review has status `rolled_back` and the report contains the additional object `backup`. The expected counters are from the original `neurofs-learn-report/1`. If they no longer agree with the current database, the core cancels without modification.

Newly created edges are removed only if they are supported exclusively by this information item and have the unique learning priorities `base_weight=0` and `base_confidence=0.5`. Previous edges are retained and recalculated from the remaining documents. Only by this import orphaned nodes and then approved, now unused relations are removed.

## Learning manifest

Required fields are `protocol`, `source.kind`, `source.locator`, `item.external_ref`, `item.content_hash` and at least one claim with `subject_name`, `relation` and `object_name`. Optional default values are:

- Node types: `concept`
- Source reliability: `1.0`
- Evidence: `support`
- Extraction safety: `1.0`

The CLI reads a maximum 8 MiB large UTF-8-JSON Manifesto. One batch contains a maximum of 500 claims. Without `--commit`, the fully calculated plan is rolled back:

```powershell
.\scripts\nss.ps1 --json learn batch .\docs\examples\network.json
.\scripts\nss.ps1 --json learn batch .\docs\examples\network.json --commit
```

The report always contains `committed`, `source`, `item`, `changes`, `claim_count`, `claims` and `identity_merged`. Each claim response contains the resolved nodes, the canonical relation, previous and current edge values, the change type and the resulting evidence. Preview IDs are provisional and may not be stored or used as a permanent reference.

## MCP contract

| Tool | Do you know what you're doing? | Use |
| --- | ---: | --- |
| `neurofs_learning_plan` | Yes | Check claims with the real core rules and show changes |
| `neurofs_remember` | Yes | Save a confirmed claim atomically |
| `neurofs_remember_batch` | Yes | Save a confirmed claim batch atomically |
| `neurofs_resolve` | Yes | Dissolve existing identities and curated aliases |
| `neurofs_activate` / `neurofs_context` | Access metadata only | Retrieve relevant associations |
| `neurofs_answer` | Access metadata only | Answering direct and indirect knowledge separately |
| `neurofs_explain` | Yes | Show evidence and origin of an edge |

For an interactive AI client, the safe normal case is:

1. Analyze text outside the core.
2. `neurofs_learning_plan` with the recognized claims.
3. Changes and especially contradictions show the user.
4. Only after confirmation send the same data to `neurofs_remember_batch`.

`neurofs_remember` remains compatible for existing clients. Both writing tools now deliver the same versioned change report as the CLI. An identical repeat call is idempotent.

## Identity and privacy boundaries

- Knowledge database contains claims and references with contentshash. Review files can contain additional original quotes and local file paths.
- Similarity, common neighbors and indirect paths never create identity.
- `Heizung → Wärme ← Feuer` remains a structure of two claims and does not become `Heizung IST Feuer`.
- Indirect activation is not persistent as a new edge.
- Objection does not overwrite a source, but remains explainable as its own evidence.
- The core does not call up network services or an AI model.

## Error

The Core-CLI delivers an object with `error` stderr and one of zero different exit code in JSON mode for errors. MCP translates the same error into a tool result with `isError=true`. In case of a learning error, the entire transaction is rolled back. The client may then send the same corrected batch again.

## Preview and commit a learning plan over MCP

A client sends the same claims to `neurofs_learning_plan`:

```json
{
  "name": "neurofs_learning_plan",
  "arguments": {
    "source_kind": "document",
    "source_locator": "wissen/feuer.txt",
    "external_ref": "abschnitt-1",
    "content_hash": "sha256:abc123",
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
}
```

Shortened answer:

```json
{
  "protocol":"neurofs-learn-report/1",
  "committed":false,
  "changes":{"new_nodes":2,"new_edges":1,"new_evidence":1},
  "identity_merged":false
}
```

After confirmation, the client passes unchanged arguments to `neurofs_remember_batch`. The answer has the same structure, but `"committed":true`. Thus, the AI itself does not check the database rules. Preview and commit are both validated by the same core.
