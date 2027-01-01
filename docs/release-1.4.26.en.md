# NSS 1.4.26 · Relation vocabulary, self-links and values

[Deutsch](release-1.4.26.md) · [Documentation](README.md)

NSS 1.4.26 follows from the full Sun test run with 1.4.25. The race was safe, but left 19 candidates open. The majority of this was not an unsubstantiated knowledge, but an explicitly formulated claim with a relation name that had not yet been approved.

## New relationship vocabulary

The built-in catalogue contains ten additional general relations:

| Relation | Meaning | Example |
| --- | --- | --- |
| `BETRAEGT` | has a specified value | `Temperatur --BETRAEGT--> 5778 Kelvin` |
| `ERHOEHT_SICH_UM` | Reflexive change in quantity | `Massenanteil --ERHOEHT_SICH_UM--> einige Prozentpunkte` |
| `BILDET_ZENTRUM_VON` | Central spatial position | `Sonne --BILDET_ZENTRUM_VON--> Sonnensystem` |
| `LIEGT_OBERHALB_VON` | facing vertical position | `Chromosphäre --LIEGT_OBERHALB_VON--> Photosphäre` |
| `ERREICHT` | achieves a single objective | `Neutrinos --ERREICHT--> Erde` |
| `ERSTRECKT_SICH_IN` | reaches into an area | `Konvektionszone --ERSTRECKT_SICH_IN--> Chromosphäre` |
| `DRINGT_EIN_IN` | penetrates into an area | `Material --DRINGT_EIN_IN--> Magnetfeldstruktur` |
| `ZERLEGT` | Disassembles an objective | `Instabilität --ZERLEGT--> Magnetfeldbündel` |
| `VOLLENDET` | completes a work | `Rowland --VOLLENDET--> Atlas des Sonnenspektrums` |
| `DOMINIERT` | dominates a connection | `thermische Strahlung --DOMINIERT--> Wärmeleitfähigkeit` |

Time forms and separable variants are canonized. For example, `VOLLENDETE`, `REICHT_HIN_IN` and `DRINGT_IN_EIN` are depicted on their stable forms.

## Reflexive changes and directed effects

The wording

```text
Der Massenanteil hat sich um einige Prozentpunkte erhöht.
```

does not mean that the mass share actively increases the percentage points. NSS therefore shows `ERHOEHT` only with the documented reflexive and `um` construction to `ERHOEHT_SICH_UM`. The direction is again examined deterministically.

## Protection rules

- Subject and object must not be the same concept. A generated edge `Sonne --WIRD_ROETLICHER--> Sonne` is blocked before the model decision.
- `von A bis B` remains a multi-part area statement and will not be reduced to objective `B`.
- `im Mittel` must not disappear from a permanent indication. A generalized `BENOETIGT` claim is not learned.
- All new relations need literal predicates, anchored nodes and a suitable grammatical direction.

## Closely limited automatic review

After a positive local second review with at least `0.95`, the new literal relations as well as `ABSORBIERT` and `WIRD_GEMESSEN_MIT` can be automatically accepted. The lower threshold only applies with `threshold_override: explicit_literal_binding`. The other technical and semantic tests remain mandatory.

## Expected results for the Sun text

Applying the new screening to the 19 open candidates of the 1.4.25 run, 14 are recognized as well-known claims, four remain consciously open as new proposed relations and the wrong self-edge is technically rejected. The four still open meanings concern a surface display, a cooling time with event subject, the propagation as a sound wave and the end of a contraction by nuclear fusion. They are not quickly added to the catalogue.

## Compatibility

- Program version: `1.4.26`
- Extract prompt: `nss-ollama-de-v30`
- Review prompt: `nss-ollama-review-de-v38`
- SQLite Schema version: still `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

A rerun of the same file after an older review requires `--force` to actually use the new prompt and relation catalog.
