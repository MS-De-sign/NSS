# NSS 1.4.16 · Reuse reviews and find missed sentences

[Deutsch](release-1.4.16.md) · [Documentation](README.md)

NSS 1.4.16 prevents a repeated analysis command from consuming several minutes of local AI time and then still displays the older review file. In addition, clearly formulated, source sentences completely overlooked in the first stage receive a limited second extraction opportunity.

## Existing review files will be reused immediately

Source, content and Analyzer version jointly determine the normal job ID. If there is already a full review file for this, NSS ends the same `--review` call before the first Ollama request:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review
```

```text
NSS ingestion review_reused: 117 candidates not saved, review required
  Review file: ...\<job-id>.review.json
  Existing review reused: yes (no new Ollama analysis)
```

This means that console numbers and saved file can no longer come from two different model runs.

## `--force` creates a separate experiment

If Ollama is to re-analyse the same text intentionally, `--force` will be added. NSS does not overwrite the old review file, but reserves a new identifier:

```text
initial job:          <job-id>
forced rerun:         <job-id>-r2
another rerun:        <job-id>-r3
```

In this way, model variations can be compared without losing older candidates or already made decisions.

## Targeted coverage check

A small local model can omit a single unique sentence despite correct structured response. NSS therefore checks the sentence cover after the first extraction.

A sentence is only added if:

- it contains a strong reusable relationship signal such as `verhindert`, `erzeugt`, `verursacht`, `besteht aus`, `führt zu`, `beeinflusst` or `gehört zu`.
- neither a valid candidate nor a blocked candidate has any evidence from this sentence.
- the sentence is completely in the current source section.

The follow-up run continues to work with schema forced output. His candidates undergo the same canonization, direction, role, modality, evidence and second review as candidates of the first pass. The relationship signal itself is never stored directly as knowledge.

Example

```text
So haben die Dämme am Fluss die Überflutung der Felder verhindert.
```

If this sentence has been omitted at first, it will appear during the run:

```text
Chunk 9/12: checking coverage for 1 missed source claim
```

A valid result may then be:

```text
Dämme am Fluss --VERHINDERT--> Überflutung der Felder
```

In the end, the additional effort is visible:

```text
Coverage check: 1 source sentence in 1 targeted follow-up run
```

## Machine-readable diagnosis

`neurofs-ingest-report/1` receives only optional fields:

```json
{
  "coverage_sentence_count": 1,
  "coverage_retry_count": 1,
  "existing_review_reused": false
}
```

With reuse `status` is additionally `review_reused` and `existing_review_reused` is `true`. Older clients can ignore all new fields.

## Compatibility

- Program version: `1.4.16`
- Extract prompt: `nss-ollama-de-v20`
- Review prompt: `nss-ollama-review-de-v28`
- SQLite Schema: unchanged version 1
- Stable Analyzer, Learning, Review, MCP and Core interfaces: compatible
- no changes to already stored knowledge data
