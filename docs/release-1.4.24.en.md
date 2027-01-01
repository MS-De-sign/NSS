# NSS 1.4.24 · Scattering, measurement and naming

[Deutsch](release-1.4.24.md) · [Documentation](README.md)

NSS 1.4.24 follows from the comparison of the second large solar course with 1.4.23. The number of open candidates had already fallen from 25 to 19. However, two automatically assumed claims showed that closeness to words alone is not enough: a concept can occur in the same claim without being a subject or direct object of the relation.

## `BASIERT_AUF` binds the sentence object

```text
Die freigesetzte Energie beruht auf Kernfusion in der Proton-Proton-Reaktion.
```

The energy is the grammatical owner of `beruht auf`. Nuclear fusion is behind `auf` and is its complement. NSS therefore blocks the blank edge:

```text
Kernfusion --BASIERT_AUF--> Proton-Proton-Reaktion
```

A subsequent explanation or apposition does not change these roles.

## Distinguish a scattering mechanism from its location

```text
Durch Rayleigh-Streuung in der Erdatmosphäre wird Sonnenstrahlung gestreut.
```

Here's `Rayleigh-Streuung` of the direct `durch` bonded mechanism. The `Erdatmosphäre` is the location of the process. NSS therefore accepts:

```text
Sonnenstrahlung --WIRD_GESTREUT_DURCH--> Rayleigh-Streuung
```

The atmosphere is not stored as a scattering mechanism.

## Distinguish locations from possessive phrases

From `nahe dem inneren Rand des Orionarms der Milchstraße` follows a location near the edge or Orion arm. `Milchstraße` is only a nested genitive owner and does not become a direct target of `BEFINDET_SICH_IN`.

## Distinguish measurement methods from causes

Passive formulations of this kind are canonized:

```text
Die Rotation wird über die Verschiebung von Spektrallinien bestimmt.

Rotation --WIRD_GEMESSEN_MIT--> Verschiebung von Spektrallinien
```

`WIRD_BESTIMMT_VON` would be too causal here and is not used.

## Checks for studies and naming relations

According to all deterministic source, role, direction, modality and node tests, clearly formulated claims may be automatically accepted starting with a positive local test security of `0.95`:

```text
Helioseismologie --UNTERSUCHT--> Eigenschwingungen der Sonne
Absorptionslinie --WIRD_BEZEICHNET_ALS--> Fraunhoferlinie
```

The global threshold remains unchanged. Ambiguity, unclear references to earlier terms, custom relations and contradictions remain open.

## More precise rechecks

The consistency check only repeats a model rejection if its justification actually describes the concrete relation as proven. The general sentence `the source states ...` is no longer sufficient. Thus, a technically correct rejection cannot accidentally turn into an assumption.

## Compatibility

- Program version: `1.4.24`
- Extract prompt: `nss-ollama-de-v28`
- Review prompt: `nss-ollama-review-de-v36`
- SQLite Schema: unchanged version `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

Reviews already created will not be changed. A comparison of the same text with 1.4.24 therefore requires `--force` again.
