# NSS 1.4.11 · Prevent a relation from leaking into another clause

[Deutsch](release-1.4.11.md) · [Documentation](README.md)

NSS 1.4.11 hardens the local learning process by means of the renewed large forest run. In particular, the version prevents an already known relationship from being transferred to an inappropriate sentence solely because of its name or an earlier area of knowledge.

## What has changed

### A catalog entry cannot establish a fact

Ollama continues to receive known relation names as permissible vocabulary. However, each name used must be supported in the current evidence.

```text
Wälder dominieren dort, wo Bäume gegenüber Gräsern konkurrenzstärker sind.

Wälder --DARF_NICHT_GELOESCHT_WERDEN_MIT--> Bäume
Result: blocked because no predicate refers to extinguishing a fire
```

This also applies to approved custom relations. An earlier human decision authorises its meaning, not its application to any subsequent text.

### Cause and consequence remain directed

NSS now recognizes several German surface shapes of `führt zu`, without altering cause and consequence:

```text
Bodenverdichtung führt zu Schäden.
Bodenverdichtung kann zu Schäden führen.
Hochwasser, die zu Überschwemmungen führen können.
Zu Schäden können Bodenverdichtungen führen.
```

The forest set

```text
Zu ökologischen Problemen bei intensiver Waldbewirtschaftung können
Bodenverdichtungen durch Forstmaschinen führen.
```

Thus supports the claim

```text
Bodenverdichtungen durch Forstmaschinen
  --KANN_FUEHREN_ZU--> ökologische Probleme
```

He doesn't support `Intensivierung --KANN_FUEHREN_ZU--> Bodenverdichtungen`.

### “Geprägt” is bound to the correct reference word

For active, passive and attributive formulations NSS checks the reference word:

```text
das durch Entwaldung geprägte Erscheinungsbild der Länder

Erscheinungsbild der Länder --WIRD_GEPRAEGT_VON--> Entwaldung   zulässig
Länder --WIRD_GEPRAEGT_VON--> Entwaldung                         blocked
Buschlandschaften --WIRD_GEPRAEGT_VON--> Entwaldung              blocked
```

The variants `GEPRAEGT_DURCH`, `GEPRAEGT_VON` and `WIRD_DURCH_GEPRAEGT` are shown on `WIRD_GEPRAEGT_VON`. The variants `VERMINDERT` and `VERMINDERN` become `VERRINGERT`.

### Names and alternatives

A coordinated organizational name remains completely intact:

```text
Eidgenössische Forschungsanstalt für Wald, Schnee und Landschaft
```

Neither `Schnee` nor `Landschaft` is separated from it as its own acting subject. Single context-dependent words such as `Ausdruck`, `Form`, `Definition`, `Entwicklung` or `Vorgang` are also not adopted as automatic knowledge nodes. Compound names such as `Definition von Wald` remain permitted.

### Structural predicates remain in their clause

A subsequent `zählt zu` may not incorrectly validate an earlier `gespeichert in` than `ENTHAELT`:

```text
Kohlenstoff ist in tropischen Wäldern gespeichert,
zu denen auch Mangrovenwälder zählen.

tropische Wälder --ENTHAELT--> Kohlenstoff
Result: blocked because the structural predicate offers no direct support
```

## Results for the forest text

The 1019 candidates from the complete 1.4.10-forest test run were sent again without Ollama call and without write access to review or database by the deterministic 1.4.11 rules. By atomic divisions 1027 individual results were created. A duplicate was merged.

```text
32 claims eligible for rule checks
1 claim without automatic approval
43 pending relation proposals
950 candidates blocked by rules
```

In the original run 109 proposed relations were open. The false extinguishing relationship, the swapped cause-effect claim, the two false deforestation subjects and the separated parts of the research institute name are neither approved claims nor open proposals under 1.4.11.

## Check existing forest job again

Re-extracting the entire text is not necessary. After the build, the existing review file can be processed with the new review prompt:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Example for the start of output:

```text
Re-review 1/6: checking existing candidates
Re-Review 1/6: memory comparison (...)
Re-Review 1/6: local second review ...
```

The command creates a new derived review file. It doesn't change the original job and the knowledge database. Only a later explicit `review commit` stores confirmed claims.

## Compatibility

- Program version: `1.4.11`
- Extract prompt: `nss-ollama-de-v15`
- local review prompt: `nss-ollama-review-de-v19`
- SQLite Schemaversion: unchanged `1`
- Learning, Review, Analyzer and MCP protocols: unchanged
