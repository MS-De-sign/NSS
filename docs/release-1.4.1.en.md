# NSS 1.4.1 · Recheck existing candidates

[Deutsch](release-1.4.1.md) · [Documentation](README.md)

NSS 1.4.1 improves the supervised local learning process using a real climate document with 49 sections and 790 generated candidates. The focus is not a new memory function, but less manual work with at least the same protection of knowledge database.

## Re-Review

A review file that has not yet been edited manually can be re-evaluated with the current rules:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

The command uses the already saved candidates, evidence and context sections. He only calls memory check and second review. The first Ollama extraction is not repeated and the output therefore confirms:

```text
Re-review <new-job-id>: <pending> pending / <total> total
  New extractions: 0
  Review file: ...\ingestion\<new-job-id>.review.json
  Re-review time: 00:04:12.345 (252.345 seconds)
```

The new file contains `parent_job_id`. The output file remains unchanged. An identical second call uses the already generated derived review file and identifies this with `Bestehende Prüfliste erneut geladen`. Its runtime then measures only the loading of the result, not the original review.

If the local model responds with an incomplete JSON despite automatic repetitions, the entire re-review will not stop. The candidate will remain open for manual examination and the remaining sections will be further examined. The summary shows these cases separately:

```text
Pending manual review after an incomplete model response: 1
```

## Stricter memory classification

The local AI may no longer freely expand the classification beyond the read snapshot:

- only one supported exact edge can produce `supports_existing` or `contradicts_existing`,
- an opposite direction declared in relation catalog is also considered to be an exact semantic connection,
- Neighbouring edges lead to `related_existing` at most.
- without matching stored nodes the candidate `new` remains,
- different model classifications are visibly discarded.

Source check and memory classification remain separate. Prior knowledge therefore cannot continue to confirm an unencumbered claim or block a new topic.

## Deduplication and safe relation mapping

Identical triples are presented only once per learning assignment. Up to eight additional evidence remain visible on the candidate. Common, clearly synonymous relations are normalized before the second review, for example:

```text
IST_TEIL_VON       → TEIL_VON
UMFASST            → ENTHAELT
GRUENDET_SICH_AUF  → BASIERT_AUF
FUNKTIONIERT_ALS   → DIENT_ALS
```

Unclear changes in meaning remain proposed relations and are not automatically assigned solely due to similar spelling.

## Additional structural tests

NSS now locks, among other things:

- unclosed brackets and aborted number phrases.
- Sentence fragments ending with a small verb or fill word,
- pure numbers without quantity or time designation,
- when sharing lost common reference words.

Example

```text
Incorrect: radiometrische Datierung --ERMOEGLICHT--> vulkanogener Sedimente
```

The candidate remains locked until a complete object such as `absolute Altersbestimmung vulkanogener Sedimente` has been formed from it.

## Results for the climate text

The purely deterministic 1.4.1-preliminary review was applied to the existing 790-candidate review file, without accessing Ollama or the database:

```text
before: 790 candidates, 123 pending relation proposals
after: 748 candidates,  62 pending relation proposals
merged: 43 duplicate candidates
```

This measurement does not yet evaluate the subsequent decisions of the local model. It shows only the reproducible effect of the new rules.

## Compatibility

The SQLite schema version, learning protocols and core commands remain unchanged. NSS 1.4.1 uses `nss-ollama-de-v8` for new extractions and `nss-ollama-review-de-v8` for the local second review.
