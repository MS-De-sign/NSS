# NeuroFS 0.7 · Understand and normalize relations

[Deutsch](architecture-0.7.md) · [Documentation](README.md)

Version 0.7 separates grammatical form from meaning. An analyzer can recognize multiple ways of expressing a relation while storing one stable name for it.

```text
„Defekte Kabel können Brände verursachen.“
                    |
                    v
        KÖNNEN_VERURSACHEN        grammatical variant
                    |
                    v
         KANN_VERURSACHEN          canonical relation
                    |
          +---------+---------+
          |                   |
     family=causal      modality=possible
          |                   |
          +---- base=VERURSACHT
```

`KANN_VERURSACHEN` remains separate from `VERURSACHT`. The database therefore does not claim that a possible result is mandatory. Singular, plural, spaces, hyphens and German umlaut/ASCII spellings do not create separate edges.

## Dimensions of meaning

The catalogue describes each built-in relation via:

- Family: cause, dependency, structure, classification, transfer, comparison, space, time, security or general association.
- Basic relationship: common core of meaning of various modalities.
- Modality: claims, possible, likely, necessary, recommended, forbidden or allowed.
- Polarity: positive or negative claim.
- Direction: directional or symmetrical.
- Counterrelation: technical reading direction in the opposite direction, if known.
- Transitivity: technical property of certain relationships such as `TEIL_VON`.

The catalogue is open: unknown relation names are allowed for reasons of backward compatibility. Analyzers should use the canonical names if possible.

## No implicit inference

Inverse and transitive data are metadata, not permission to create new facts. From

```text
A --UNTERART_VON--> B
B --UNTERART_VON--> C
```

a query can later activate an explainable path. 0.7 persists from this but not automatically `A --UNTERART_VON--> C`. The same applies to symmetrical and inverse relationships. So origin and actual claim of the source remain.

## Interfaces

The core normalizes known aliases at `link create` and `evidence observe`. The Ingestion and MCP path normalizes in the preview or before saving.

```powershell
.\scripts\neurofs.ps1 relation list
.\scripts\neurofs.ps1 relation describe KÖNNEN_VERURSACHEN
```

The JSON output is suitable as a controlled vocabulary for a later AI analyzer. A model then extracts concepts and chooses a relation from this catalog. NeuroFS remains responsible for deduplication, evidence, contradiction and recall.

## 0.7 limits

- The built-in reference analyzer remains deliberately small.
- Conditions and quantities are not yet modeled as their own hyperedges.
- The catalogue does not merge identity.
- Existing custom relation names are not migrated automatically.
- Transitive, inverse and symmetrical metadata do not create new edges.

## Practical example: canonize linguistic variant

```powershell
.\scripts\neurofs.ps1 relation describe KÖNNEN_VERURSACHEN
```

Sample output, shortened:

```text
KANN_VERURSACHEN family=causal base=VERURSACHT modality=possible
polarity=positive direction=directed transitive=no
```

Therefore, the canonical name is saved when creating the following:

```powershell
.\scripts\neurofs.ps1 link create 10 11 "können verursachen" --confidence 0.8
```

```text
edge ...: 10 --KANN_VERURSACHEN--> 11
```

Neither `VERURSACHT` nor another edge emerges from the possible claim.
