# NSS 1.4.15 · Lists of causes, context and model replies

[Deutsch](release-1.4.15.md) · [Documentation](README.md)

NSS 1.4.15 recovers correctly proven knowledge, which the strict protection rules of 1.4.14 had rejected unnecessarily. The automatic assumption remains conservative: Only demonstrable misdecisions with lists, section boundaries and incomplete model responses are relaxed.

## Analysis and review

A new file will continue to be checked:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

An existing, not yet manually edited review file can be checked without new extraction:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

`recheck` creates a new review file. It does not change the original list or `knowledge.db`. Only an explicit `review commit` stores knowledge.

## Preserve lists of causes

From this list:

```text
durch reine Bruchtektonik entstehen folgende Formen:
Blockgebirge
Bruchgebirge
Schollengebirge
```

three directed edges are created:

```text
reine Bruchtektonik --VERURSACHT--> Blockgebirge
reine Bruchtektonik --VERURSACHT--> Bruchgebirge
reine Bruchtektonik --VERURSACHT--> Schollengebirge
```

Previous list entries are no longer treated as supposedly omitted restrictions of the current entry. Complete causes in relative sentences are also preserved:

```text
gegeneinander drückende Lithosphärenplatten --VERURSACHT--> Gebirge
```

## Pronouns after a chunk boundary

The extraction text remains limited to the set section size. However, the deterministic evidence check receives up to two complete sentences from the end of the previous section. This makes it possible to check the following limit:

```text
Gebirge sind Barrieren.

Je nach ihrer Höhe und Ausdehnung haben sie großen Einfluss auf Klima und
Wettergeschehen.
```

The result remains accurate:

```text
Gebirge --BEEINFLUSST--> Klima
Gebirge --BEEINFLUSST--> Wettergeschehen
```

The additional context is not sent for extraction itself and therefore does not create double candidates.

## “Steht für” uses an existing relation

`STEHT_FUER` is not a new relation name. NSS represents the formulation after a solid role and direction test to `STELLT_DAR`:

```text
Hügelland --STELLT_DAR--> Ansammlungen von Kleinerhebungen
```

A switched direction is technically rejected. The C++ core also canonizes manual input from `STEHT_FUER` and `STEHEN_FUER` to `STELLT_DAR`.

## Token limits and truncated explanations

A local model can close a valid JSON object, although Ollama has ended the run due to the token limit. NSS therefore additionally checks `done_reason`. At `length`, the response is repeated with a larger output limit.

If a statement of reasons ends in the middle of the sentence, NSS will only examine this candidate separately. If the second answer remains incomplete or contradictory, the claim is not automatically accepted and remains open.

If the second review returns an already checked evidence only shortened or paraphrased, this text does not replace the original. NSS retains the true-to-word source evidence and identifies this in the diagnostic metadata.

## Result of the mountain test

The real re-review ran without a new extraction and without a database commit:

```text
Re-review <job-id>: 0 pending / 128 total
  New extractions: 0
  Re-review time: 00:00:39.591 (39.591 seconds)
```

The final result:

```text
14 automatically accepted
114 automatically rejected
0 pending
```

The previously lost statements of origin, influence and development were recovered. The previous `STEHT_FUER` proposal was correctly classified as `STELLT_DAR`. The Job ID is just a local example.

## Compatibility

- Program version: `1.4.15`
- Extract prompt: `nss-ollama-de-v19`
- Review prompt: `nss-ollama-review-de-v27`
- SQLite Schema: `1`
- Relation catalog: unchanged. Two new input aliases for `STELLT_DAR`
- Learning, review, response and MCP protocols: unchanged compatible
- PowerShell- and Linux launcher: unchanged

The full rules are in [`architecture-1.4.en.md`](architecture-1.4.en.md), the review fields in [`api-1.0.en.md`](api-1.0.en.md) and the persistent tables in [`database-schema.en.md`](database-schema.en.md).
