# NSS 1.4.10 · Sentence roles and forest regression test

[Deutsch](release-1.4.10.md) · [Documentation](README.md)

NSS 1.4.10 hardens the local learning process using the large forest test run. The version does not change the database schema or the operation of the analysis command. It improves the technical decision as to which model candidates may be processed.

## Improvements

- Concepts must be fully anchored in the evidence for automatic acceptance. Normal German bendings are allowed, only similar word beginnings are not allowed.
- Single adjectives or adverbs such as `geographisch` and `unberührt` are not taken over as independent knowledge nodes from the Ollama analysis.
- `gemäß dieser Definition` features a restricted claim. Without a context preserved in the subject, the candidate is blocked.
- Words such as `kaum`, `nur wenige` and `nicht ausschließlich` may not be lost if NSS cannot express the restriction in the current schema.
- `ENTHAELT`, `BESTEHT_AUS`, `ERMOEGLICHT`, passive designations and relative assignments are closely linked to their grammatical roles.
- A modal verb only applies to its own predicate. `X verursacht Y und kann Z schädigen` therefore remains for the first claim `X --VERURSACHT--> Y`.
- Common unique language forms are mapped to existing relations.
- Inappropriate new relation names from auxiliary verbs, properties or infinite passive forms are discarded before the local second review.
- Divided composites are safely atomic: `Mimosen- und Caesalpinaceen-Arten` is the source of `Mimosen-Arten` and `Caesalpinaceen-Arten`.

## Examples

This claim is not automatically learnable because of the lost restriction:

```text
Lateritboden speichert kaum Nährstoffe.

Lateritboden --SPEICHERT--> Nährstoffe    blocked
```

Here a name within a possession phrase cannot become a subject:

```text
Leistungen der Forstwirtschaft ermöglichen Waldwege.

Forstwirtschaft --ERMOEGLICHT--> Waldwege    blocked
```

Here two predicates remain semantically separated:

```text
Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen.

schwere Maschinen --VERURSACHT--> Bodenverdichtungen
```

Safe formulation variants do not require a new relationship group:

```text
Waldform heißt Miombo.                    → WIRD_BEZEICHNET_ALS
Bäume wachsen in Wäldern.                 → TRITT_AUF_IN
Vegetation wird von Nadelholz dominiert.  → WIRD_GEPRAEGT_VON
Wind übt Einfluss auf Wald aus.           → BEEINFLUSST
```

## Recheck the forest review

The existing review file with 1000 candidates was only read and sent again by the deterministic rules. Because of the newly supported atomic division 1012 individual results were created:

```text
34 claims eligible for automatic approval
4 claims without automatic approval
89 pending relation proposals
885 candidates blocked by rules
```

Neither the existing review file nor `knowledge.db` were changed. This is a regression of the stored model candidates, not a new Ollama run.

## Compatibility

- SQLite Schemaversion: unchanged `1`
- Extract prompt: `nss-ollama-de-v14`
- local review prompt: `nss-ollama-review-de-v18`
- existing review, analyzer, learning plan and MCP protocols: unchanged
- existing databases and review files: still readable

A re-review of an older review file automatically uses the current rules:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

The review creates a new review file. The original list and knowledge database remain unchanged until an explicit `review commit`.
