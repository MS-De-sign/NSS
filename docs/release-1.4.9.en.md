# NSS 1.4.9 · List scope and duplicate claims

[Deutsch](release-1.4.9.md) · [Documentation](README.md)

NSS 1.4.9 fixes four error classes from the real 1.4.8 race. The rules are general exams of German sentence structure and do not contain specialist lists for grass, forest or botany.

## Lists do not inherit designation

In the case of a pre-named formulation, only the concept described directly by the verb applies:

```text
Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:
Riedgräser (Cyperaceae)
```

The list calls families, not synonyms. Therefore, this candidate is blocked:

```text
Riedgräser --WIRD_BEZEICHNET_ALS--> Sauergräser
```

A direct form remains valid:

```text
Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.
Oxidationsprozesse --WIRD_BEZEICHNET_ALS--> Feuer
```

## Reflexive change has no object

`Das Erosionsverhalten änderte sich` is an intransitive claim. A model must not use a neighbouring concept as an object of a new relation. Proposals such as `AENDERT_SICH` or `AENDERT_SICH_STARK` are therefore rejected. An explicit cause or time sequence can still be modelled with an appropriate existing relation if the evidence expresses exactly this direction.

## More readable node names

A small, indeterminate article, which the model has only taken from the sentence, is removed with a clear multi-part nominal phrase:

```text
eine geschlossene Pflanzendecke auf dem Boden
→ geschlossene Pflanzendecke auf dem Boden
```

The rule is deliberately tight. It does not merge concepts, does not guess synonyms and does not change already stored nodes.

## Detect duplicate claims from the same evidence

If the model creates a literal object for the same subject, the same relation and the same evidence, and once a recognisable description, NSS retains the literal form. In the grass run, for example:

```text
geschlossene Pflanzendecke auf dem Boden
  --VERRINGERT--> flächenhafte Abtragung (Denudation)
```

The additionally reconstructed form `Abtragung des Bodens` is not taken over as second edge. On the other hand, with an explicit listing like `Feuer erzeugt Wärme und Licht`, both different objects are preserved.

## Measured regression effect

The 38 candidates of the real 1.4.8 race were led again by the deterministic shielding with 1.4.9, without calling again Ollama:

```text
13 claims eligible for automatic review
25 candidates blocked by rules
0 pending relation proposals
```

The old review file and `knowledge.db` were not changed. A new Ollama run can formulate other candidates and therefore remains a test of its own.

## New test run

An already started process uses the version loaded at startup until its end. A new 1.4.9 race will continue to apply:

```powershell
.\scripts\analyze.ps1 file .\wissen-gras.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

Without `review commit`, no candidate will enter knowledge database.

## Compatibility

- Program version: `1.4.9`
- Extract prompt: `nss-ollama-de-v13`
- Review prompt: `nss-ollama-review-de-v17`
- SQLite Schema: unchanged version 1
- Public learning, review, analyzer and MCP protocols: unchanged
