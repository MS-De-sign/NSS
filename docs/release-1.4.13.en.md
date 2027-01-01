# NSS 1.4.13 · Preserve qualifications and causes

[Deutsch](release-1.4.13.md) · [Documentation](README.md)

NSS 1.4.13 improves the automatic processing of texts whose claims apply only to a specified subset. In addition, explicit causes of origin are classified uniformly and correctly in the graphs.

## What changes for users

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

A review file that has not yet been edited manually can be checked with the new rules without further extraction:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

The real control of this release resulted in:

```text
Re-review <job-id>: 0 pending / 190 total
  New extractions: 0
  Re-review time: 00:00:35.491 (35.491 seconds)
```

The Job ID is just a local example. `recheck` creates a new review file, but does not change the initial list or the knowledge database. Only a later, explicit `review commit` may store approved knowledge.

## Limitations remain part of the claim

From this evidence:

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Vegetation.
```

must not be the too general

```text
Gebirge --BEEINFLUSST--> Vegetation
```

arise. NSS now detects omitted restrictive adjectives, participatorys and predetermined spatial scopes. If the current binary claim format cannot get the restriction, the candidate will be rejected.

Universal set words, on the other hand, do not change the identity of a node:

```text
Alle Gebirgstypen  →  Gebirgstypen
sämtliche Gebirgsformen  →  Gebirgsformen
```

The original model value remains visible as an optional diagnostic field in the review file.

## Represent an origin as an active cause

Several German sentence forms give the same directed meaning:

```text
Deckengebirge entstehen durch starken seitlichen Schub.
→ starker seitlicher Schub --VERURSACHT--> Deckengebirge

Tektonisches Gebirge, das durch Tektonik entstanden ist.
→ Tektonik --VERURSACHT--> Tektonisches Gebirge

Durch reine Bruchtektonik entstehen folgende Formen: Blockgebirge.
→ reine Bruchtektonik --VERURSACHT--> Blockgebirge
```

Normalization is only performed if both concepts and the explicit pattern of origin are bound in the original evidence. A `kann` in a later sentence does not weaken the previous, clearly claimed cause.

## Areas and unclear proposed relations

`VERBREITET_IN` and `IST_VERBREITET_IN` are shown on the existing canonical relation `TRITT_AUF_IN`. However, a composite area such as `Polarregionen bis in die Tropen` is not learned as a single node. Also a two-part indication `von Alaska bis nach Feuerland` is not stored as half `REICHT_BIS_NACH`-claim. The non-specific relation `MACHT_ZU` is also technically blocked.

## Shorter local model responses

The first Ollama extraction requires no more than 16 candidates per section and explicitly instructs the model not to use the limit artificially. With 1600 characters, there are about 14 candidates. This reduces the risk of cut-off JSON responses. The automatic division of long answers remains as an additional backup.

## Result of the mountain test

The review of the existing review file decided all 190 results:

```text
10 automatically accepted
180 automatically rejected
0 pending
```

Confirmed were only literally and precisely documented claims. Flat-rate climate or vegetation statements, lossy area indications and inappropriate projected relations were excluded. No knowledge was stored during the test.

## Compatibility

- Program version: `1.4.13`
- Extract prompt: `nss-ollama-de-v17`
- Review prompt: `nss-ollama-review-de-v23`
- SQLite Schema: `1`
- Learning, review, response and MCP protocols: unchanged compatible
- existing PowerShell and Linux launcher: unchanged

The full rules are in [`architecture-1.4.en.md`](architecture-1.4.en.md), the review fields in [`api-1.0.en.md`](api-1.0.en.md) and the persistent tables in [`database-schema.en.md`](database-schema.en.md).
