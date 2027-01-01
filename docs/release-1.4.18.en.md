# NSS 1.4.18 · Passive absorption, names and grammar

[Deutsch](release-1.4.18.md) · [Documentation](README.md)

NSS 1.4.18 hardens the learning process against three general language errors that became visible in the solar test. The rules are not tailored to the sun or astronomy. They apply to every German source text.

## Passive absorption

A passive set first calls the recorded object. In the knowledge graph, however, the absorber of the output nodes must be:

```text
Source:
Strahlung aus der Photosphäre wird in der Chromosphäre absorbiert.

correct:
Chromosphäre --ABSORBIERT--> Strahlung aus der Photosphäre

incorrect:
Strahlung aus der Photosphäre --ABSORBIERT--> Chromosphäre
```

The technical test detects `wird/werden/wurde/wurden` together with an absorption form and a medium according to `in`, `von` or `durch`. A candidate swapped by the analyzer is turned into the active graph direction once. An already correct candidate remains unchanged.

## Names in relative clauses

A designation according to `der`, `die` or `das` belongs to the direct reference term of the relative sentence:

```text
Source:
Die Heliumfusion setzt in Form einer gigantischen Explosion ein,
die als Helium-Blitz bezeichnet wird.

gigantische Explosion --WIRD_BEZEICHNET_ALS--> Helium-Blitz
```

The more general claim

```text
Heliumfusion --WIRD_BEZEICHNET_ALS--> Helium-Blitz
```

is technically rejected. This means that the local second review can no longer automatically approve an incorrect assignment.

## Grammatically complete node names

The removal of an article can change the German adjectives. `der strahlende Rest der Sonne` must not be used to create the node `strahlende Rest der Sonne`. 1.4.18 recognizes this article-dependent form and blocks the damaged candidate from learning.

The rule is deliberately conservative. If NSS cannot make the correct articleless form safe, it rejects the candidate instead of storing a hard-to-detect dublette.

## Test

A new run requires `--force` if a review file is already available for the same text and the same Analyzer configuration:

```powershell
.\scripts\analyze.ps1 file .\wissen-sonne.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

It is expected in particular that:

- no edge `Strahlung --ABSORBIERT--> Chromosphäre`,
- no designation of the general `Heliumfusion` as `Helium-Blitz`.
- No nodes `strahlende Rest der Sonne`.

The run continues to store nothing directly. Only a later, consciously executed review commit writes confirmed claims to the database.

## Compatibility

- Program version: `1.4.18`
- Extract prompt: `nss-ollama-de-v22`
- Review prompt: `nss-ollama-review-de-v30`
- SQLite scheme: unchanged `1`
- Analyzer, review, learning and MCP protocols: unchanged
