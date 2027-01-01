# NSS 1.4.17 · Reuse known terms and distinguish forms of radiation

[Deutsch](release-1.4.17.md) · [Documentation](README.md)

NSS 1.4.17 improves the transition between a new text and the already existing knowledge graph. Each concept should appear once and be reachable through many supported relationships. At the same time, existing knowledge must never be misunderstood as evidence of a new claim.

## What changes

Before the first Ollama extraction, NSS read-only searches for stored concepts and aliases whose complete sequence of words occurs in the current source section. Not more than 24 canonical display names are given as write instructions.

```text
existing memory:      Feuer, Wärme, Licht, Sonne
new source text:      Die Sonne erzeugt Wärme und Licht.
hints for Ollama:     Sonne, Wärme, Licht
```

A later confirmed candidate uses the existing nodes `Wärme` instead of creating a differently written doppelganger. The clues have no proof:

```text
Sonne und Wärme sind vorhanden
≠
The new source supports the claim that the Sun produces heat.
```

Only the source text may justify the edge.

## Protection of composite concepts

The comparison uses complete sequences of words. Partial words are not enough:

```text
Wärme                → match for the existing node Wärme
Wärmeleitfähigkeit   → separate concept, no match for Wärme
Sonnenwärme          → separate concept, no match for Wärme
```

This makes the use more accurate without merging different meanings.

## New general relations

The built-in catalogue now contains:

```text
Sonne              --STRAHLT_AUS----------> Licht
Material           --ABSORBIERT------------> Strahlung
Luftmoleküle       --STREUT----------------> kurzwelliges Licht
kurzwelliges Licht --WIRD_GESTREUT_DURCH--> Luftmoleküle
```

`STREUT` and `WIRD_GESTREUT_DURCH` belong to the family `optical` and are directed opposite directions. They are not mixed with `STEUERT` or `WIRD_GESTEUERT_DURCH`.

The built-in definitions can be displayed directly:

```powershell
.\scripts\nss.ps1 relation list
```

Relevant section of the output:

```text
STREUT                 optical   base=STREUT       modality=asserted  polarity=positive  directed
WIRD_GESTREUT_DURCH    optical   base=STREUT       modality=asserted  polarity=positive  directed
ABSORBIERT             transfer  base=ABSORBIERT   modality=asserted  polarity=positive  directed
STRAHLT_AUS            transfer  base=STRAHLT_AUS  modality=asserted  polarity=positive  directed
```

Additional surface shapes are canonized:

```text
abstrahlt / emittiert  → STRAHLT_AUS
freisetzt              → SETZT_FREI
erfolgt durch          → WIRD_BEDINGT_DURCH
liegt in               → BEFINDET_SICH_IN
beruht auf             → BASIERT_AUF
```

## A/B test without memory hints

The existing switch now disables both read-only levels:

```powershell
.\scripts\analyze.ps1 file .\wissen-sonne.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --auto-review `
  --review `
  --no-memory-context `
  --force
```

Without the switch, terming instructions are used before extraction and the previous edge comparison during the second review.

## Compatibility

- Program version: `1.4.17`
- Extract prompt: `nss-ollama-de-v21`
- Review prompt: `nss-ollama-review-de-v29`
- SQLite Schemaversion: unchanged `1`
- Analyzer, Learning, Review and MCP protocols: unchanged
- existing edges will not be renamed afterwards
