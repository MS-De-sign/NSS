# NSS 1.4.2 · Group decisions and lists

[Deutsch](release-1.4.2.md) · [Documentation](README.md)

NSS 1.4.2 lowers manual work after a local analysis without automatically unlocking unknown relations or unencumbered knowledge. The basis were the 83 still open entries of the successful 1.4.1 review of an extensive climate document.

## Edit proposed relations as a group

Several occurrences of the same unknown relationship name no longer need to be decided individually. Open groups can be displayed first:

```powershell
.\scripts\analyze.ps1 review groups <job-id>
```

Example

```text
KOOPERIERT_MIT (5 pending proposals)
  possible mapping: VERBUNDEN_MIT
  Klimatologie -> Physik
  Forschungseinrichtung -> Universität
```

Then a group can be assigned to an existing relation, for example:

```powershell
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map `
  --relation VERBUNDEN_MIT
```

Alternatively, `reject` and the conscious catalog approval `approve-new` are available. NSS validates all claims concerned in advance. If only one assignment is invalid, no entry of the group will be changed.

The usual interactive call offers the grouped relations check first:

```powershell
.\scripts\analyze.ps1 review <job-id>
```

## Second review of unknown relations

Unknown relations went directly into the manual review file. Now the second local AI is also examining the proposed directed tripel against the associated evidence excerpt:

- their assessment shall be recorded as a decision-making statement.
- any deterministically valid proposal remains open manually,
- the model must not automatically accept or reject the proposal.
- never automatically record in the relation catalog.

This limit was supplemented by a real 1.4.2 test: The 9B model had automatically rejected 21 unknown relations and lost several literally documented claims. For example, the mere fact that `WEICHT_AB_VON` or `HAT_VERTIKALE_AUSDEHNUNG` were not yet included in the catalogue made it wrong to reject the content. Such decisions are now technically excluded. The deterministic pre-filter may continue to block clearly broken candidates.

## Validate lists by structure

The general approval threshold remains `0.98`. Only an explicit structural enumeration may occur from `0.95` if all of the following conditions are met:

- Relation is `BESTEHT_AUS` or `ENTHAELT`,
- at least two candidates share subject, relation and evidence excerpt,
- Subject and objects are complete concepts anchored in the text,
- the supporting evidence contains a recognisable list and a structural formulation.
- it is not an uncertain context statement.

The review explicitly logs this exception. A single claim with the same certainty remains open.

## Further hardening

Newly recognized and technically blocked are among others:

```text
Klimazustand der letzten 2
aus tauenden Dauerfrostböden
durch Verwitterung
ihre Auswirkungen auf Ökosysteme
8 Millionen Jahren
```

In addition, the safe language variant `BEEINFLUSST_VON` → `WIRD_BEEINFLUSST_VON` is normalized before testing.

At `ENTHAELT` and `BESTEHT_AUS`, NSS also checks whether a proposed subject is only owner within a larger group of words:

```text
Source: Der Index des GISS und der NASA enthält Temperaturanomalien.
Blocked: NASA --ENTHAELT--> Temperaturanomalien
Correct grammatical subject: Index des GISS und der NASA
```

The object must also belong to the found relationship word. In the sentence `Die Definition umfasst A und nimmt B in den Blick`, the word `umfasst` only proves `A`. A candidate `Definition --ENTHAELT--> B` is therefore suspended. Real lists such as `Das Klimasystem besteht aus Atmosphäre, Hydrosphäre und Biosphäre` remain admissible.

## Check existing review again

For an 1.4.1 order, the slow first extraction does not need to be repeated:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

NSS 1.4.2 uses the new review prompt `nss-ollama-review-de-v11`, creating a new derived review. The original and the knowledge database remain unchanged. Only a later expressly confirmed review degree writes knowledge.

## Compatibility

The SQLite schema version, the learning protocols, the extraction prompt and the core commands remain unchanged. Existing NSS and NeuroFS databases can be used directly.
