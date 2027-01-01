# NSS 1.4.22 · Contiguous source phrases and lists

[Deutsch](release-1.4.22.md) · [Documentation](README.md)

NSS 1.4.22 hardens the automatic learning path by means of the solar reference course. The version prevents two types of artificial node names and at the same time repairs the automatic approval of clearly documented lists.

## A concept must come from a source phrase

A local model must not compose words from separate parts of a sentence into a new concept. From this evidence:

```text
der kurzwellige (violette und blaue) Anteil der sichtbaren Sonnenstrahlung
```

is therefore not automatically formed the more general nodes `kurzwellige Strahlung`. A multi-part node name must appear as a coherent phrase. Ordinary German forms of inflection may continue to be normalized.

Explicit designations remain possible. For example, source phrase `nach Milanković benannte Zyklen` may be stored as reusable nodes `Milanković-Zyklen`.

## Grammatically independent node names

NSS now also detects damaged consequences of several adjectives. The name wrongly composed from a flected source phrase

```text
feine dunklen Streifen
```

is closed. A correct, self-usable form would be `feine dunkle Streifen`. The technical examination does not produce this correction itself, but still requires a clearly documented candidate.

## Validate lists after the second review

Explicit structural data such as:

```text
SDO beinhaltet die Instrumente EVE, HMI und AIA.
```

form a common list group. If the local second review expands the evidence excerpt, the original group identity for the approval threshold is retained. This will allow for the automatic acceptance of clear list entries with at least `0.95` confirmed without lowering the general acceptance threshold.

## Compatibility

- Program version: `1.4.22`
- Extract prompt: `nss-ollama-de-v26`
- Review prompt: `nss-ollama-review-de-v34`
- SQLite Schema: unchanged version `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

Review files that have already been created will not be modified afterwards. For a new comparison of the same text, `--force` is required. NSS creates a new job ID and preserves the older review.
