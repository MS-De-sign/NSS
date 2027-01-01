# NSS 1.4.23 · Parentheses and the 0.95 threshold

[Deutsch](release-1.4.23.md) · [Documentation](README.md)

NSS 1.4.23 follows from the first Sun test run with 1.4.22. The version retains its protection against artificially composed terms, but now distinguishes more precisely between separate sentence parts and a single nominal phrase interrupted by an explanation in brackets.

## Explaining brackets

The phrase

```text
kurzwelliger (violetter und blauer) Anteil der sichtbaren Sonnenstrahlung
```

remains a coherent concept. NSS may bridge the parenthesis of the phrase binding. The head `Anteil` must not be skipped. The more general artificial node `kurzwellige Strahlung` is therefore blocked.

## Multipart adjective forms

The grammar exam also looks for the actual noun head behind several adjectives. This makes `der heiße innere Kern` no longer the grammatically damaged nodes `heiße innere Kern`. This complements the testing of mixed forms such as `feine dunklen Streifen` from 1.4.22.

## Reliable links between a study and its subject

The surface shapes `ANALYSIERT` and `ANALYSIEREN` are shown on `UNTERSUCHT`. Passive model designations `UNTERSUCHT_VON` and `WIRD_UNTERSUCHT_VON` are turned into the active graph direction:

```text
Eigenschwingungen werden von der Helioseismologie analysiert.

Helioseismologie --UNTERSUCHT--> Eigenschwingungen
```

## Closely limited approval from 0.95

After all deterministic proof, direction, role and node name checks, three further expressly formulated cases may be accepted in a positive local second review starting from `0.95`:

- passive `WIRD_BEEINFLUSST_VON` with clearly bound sentence object,
- a direct tied duration such as `X dauert 20 Millionen Jahre`.
- an active causal form `X löste Y aus`.

The global approval threshold is not lowered. Custom relations, ambiguous grammatical roles, context statements and contradictions remain manually open.

## Designations

The local second review receives the explicit note that both `X wird als Y bezeichnet` and `X wird Y genannt` the relation `WIRD_BEZEICHNET_ALS` evidence. If the model is also based on a refusal that the source declares exactly this designation, NSS recognizes the contradiction and re-examines the individual candidate.

## Compatibility

- Program version: `1.4.23`
- Extract prompt: `nss-ollama-de-v27`
- Review prompt: `nss-ollama-review-de-v35`
- SQLite Schema: unchanged version `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

Reviews already created will not be changed. A comparison of the same text with 1.4.23 therefore requires `--force` again.
