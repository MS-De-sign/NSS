# NSS 1.4.14 · Conditions, ownership and a second mountains test

[Deutsch](release-1.4.14.md) · [Documentation](README.md)

NSS 1.4.14 hardens the local learning process against shortened sentence fragments and a rare but dangerous inconsistency of the local AI. The aim remains to check a text to a large extent automatically without turning a correct sentence into a too general or grammatically incomplete edge of knowledge.

## Analysis and review

The normal analysis command remains unchanged:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

A review file that has not yet been edited manually can be checked with the new rules without extracting the text again:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

`recheck` creates a new review file. It does not change the initial list or `knowledge.db`. Only a later, explicit `review commit` stores approved knowledge.

## Limitations must remain complete

From this sentence:

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Niederschlagsverteilung.
```

shall not arise:

```text
meeresnahe Gebirge --BEEINFLUSST--> Niederschlagsverteilung
```

The candidate has a restriction, but leaves away the westerly zone and the north-south orientation. NSS now recognizes such missing components even in bent word forms and technically rejects the candidate.

## Preserve complete genitive phrases

A model can by accident only deliver `östlichen Gebirgsabdachung` or `Vegetation der westlichen` as a target from a common formulation such as `Vegetation der westlichen und östlichen Gebirgsabdachung`. Both terms are incomplete without their common grammatical reference. NSS 1.4.14 therefore does not store it as an independent knowledge node.

## Correct context for multiline evidence

In the case of a unique pronoun resolution, the evidence may contain several successive sentences. NSS now searches for this complete word pattern in its actual place in the original text. An earlier eponymous concept thus no longer inadvertently provides the wrong context.

## Limited approval at 0.95

The general limit of the local second review remains `0.98`. Two fully deterministic cases may be taken over from `0.95`:

- literally and precisely documented `VERHINDERT`,
- explicit causes of formation in the pattern `X entsteht durch Y`.

These exceptions do not loosen evidence, role, direction or modality checks. A merely suspected cause is still not automatically learned.

## Contradictory AI responses

For example, if the local AI responds to `reject`, but the claim in its own explanatory statement describes it as clearly correct and substantiated, NSS will only examine this candidate once again. If the second answer is consistent, it is normally guided by all approval rules. If it remains contradictory or technically fails, the candidate remains open. NSS does not derive an assumption solely from a positive explanatory text.

## Result of the mountain test

The real re-review ran without a new extraction and without a database commit:

```text
Re-review <job-id>: 0 pending / 133 total
  New extractions: 0
  Re-review time: 00:00:28.777 (28.777 seconds)
```

The final result:

```text
12 automatically accepted
121 automatically rejected
0 pending
```

The shortened climate and vegetation statements were excluded. Two previously unnecessarily open, literally documented claims could certainly be decided. The Job ID is only a local example and is different on other computers.

## Compatibility

- Program version: `1.4.14`
- Extract prompt: `nss-ollama-de-v18`
- Review prompt: `nss-ollama-review-de-v25`
- SQLite Schema: `1`
- Relation catalog: unchanged
- Learning, review, response and MCP protocols: unchanged compatible
- PowerShell- and Linux launcher: unchanged

The full rules are in [`architecture-1.4.en.md`](architecture-1.4.en.md), the review fields in [`api-1.0.en.md`](api-1.0.en.md) and the persistent tables in [`database-schema.en.md`](database-schema.en.md).
