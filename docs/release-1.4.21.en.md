# NSS 1.4.21 · Targeted rechecks and individual list items

[Deutsch](release-1.4.21.md) · [Documentation](README.md)

NSS 1.4.21 retains the successful role correction from 1.4.20, but limits its costs and prevents a new type of unnecessary compound nodes.

## Why scope matters

In the first large 1.4.20 test, the correct sentence object was found:

```text
Konvektionszellen --WIRD_BEEINFLUSST_VON--> Rotation der Sonne
Konvektionszellen --WIRD_BEEINFLUSST_VON--> inneres Magnetfeld
```

However, 130 source sentences were re-analyzed in 50 of 53 sections. Many of them had only a general modification error, which could not be clearly repaired by another model call. Compared to 1.4.19, the duration of the reference text increased from 17:23 to 22:35 minutes.

## Three repairable error classes

A role recheck is only triggered if the deterministic examination has explicitly recognised one of the following cases:

1. The candidate does not use the ruled sentence object in passive `beeinflusst`.
2. An embedded noun falsely assumes the predicate of the complete nominal phrase.
3. An anaphoric term uses a more general short form than the previously explicitly mentioned reference term.

Other reasons for refusal remain rejections and do not create an additional model call. In addition, no more than two sentences are extracted again per source section due to these role errors. Regular gaps in coverage will continue to be treated independently.

## Common list prefixes

Local models sometimes only attach a common list name to the first entry:

```text
Instrumente EVE, HMI und AIA
```

In this way, the uneven nodes `Instrumente EVE` was created next to `HMI` and `AIA`. 1.4.21 removes such a pluralistic list prefix deterministically if the text clearly contains a named list:

```text
Solar Dynamics Observatory --ENTHAELT--> EVE
Solar Dynamics Observatory --ENTHAELT--> HMI
Solar Dynamics Observatory --ENTHAELT--> AIA
```

The rule applies only to structural relations such as `ENTHAELT` and `BESTEHT_AUS` and only if further parallel list entries actually follow in the evidence.

## Compatibility

- Program version: `1.4.21`
- Extract prompt: `nss-ollama-de-v25`
- Review prompt: `nss-ollama-review-de-v33`
- SQLite Schema: unchanged version `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

`--force` must be used to re-compare a text that has already been analyzed. Older review files remain unchanged and should not be mixed with results of a newer standard version.
