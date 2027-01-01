# NSS 1.4.20 · Complete noun phrases and role checks

[Deutsch](release-1.4.20.md) · [Documentation](README.md)

NSS 1.4.20 hardens the local learning process against two general sources of false edges: embedded nouns, which mistakenly assume the main predicate, and general short forms in later pronoun references.

## Predicates refer to the head of the noun phrase

In this sentence `Sonnenstrahlung` is part of an attributive addition:

```text
Die durch die Sonnenstrahlung freigesetzte Energie beruht auf Kernfusion.
```

The relation `beruht auf` belongs to the energy phrase. The following edge is therefore technically blocked:

```text
Sonnenstrahlung --BASIERT_AUF--> Kernfusion
```

A complete phrase anchored in the text, however, can be safely used:

```text
durch die Sonnenstrahlung freigesetzte Energie --BASIERT_AUF--> Kernfusion
```

If the model cannot form an independently understandable nominal phrase, NSS leaves out the claim. A missing edge is safer than a false relationship bearer.

## Resolve a short form to a specific antecedent

A later pronoun or a shortened concept must not lose the previously introduced context:

```text
dunkle Linien (Absorptionslinien) im Sonnenspektrum ...
die Linien ..., sie werden als Fraunhoferlinien bezeichnet
```

The general nodes `Linien` would be too wide for the entire memory. NSS therefore extends the proof by the previous sentence and requires the more precise explicit reference term. If it cannot be safely taken over, the candidate will be suspended.

## Targeted follow-up run after role errors

Until 1.4.19, a sentence for the coverage check was already considered to have been edited as soon as any candidate emerged from it – even if this candidate was blocked because of a wrong sentence subject. For example, the wrong `Konvektionszone` could be rejected without winning the actually influenced `Konvektionszellen`.

1.4.20 incorporates source sentences with certain clearly recognized role errors into the existing cover run once. The second extraction order expressly instructs the model to redefine the complete subject of sentence and the concrete concept of reference.

The follow-up run is not a shortcut to learning:

1. The first candidate is technically blocked.
2. The source sentence concerned shall receive at most one post-extraction test.
3. Every new candidate goes through all deterministic rules again.
4. At `--auto-review`, the local second review continues.
5. Only a confirmed review file can be learned atomically.

## Compatibility

- Program version: `1.4.20`
- Extract prompt: `nss-ollama-de-v24`
- Review prompt: `nss-ollama-review-de-v32`
- SQLite Schema: unchanged version `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

Existing databases and review files remain readable. For a meaningful comparison of the same text, a new run with `--force` is required, because already created review files keep their former candidates unchanged.
