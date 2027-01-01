# NSS 1.2.1 · Faster reviews and weather comparison

[Deutsch](release-1.2.1.md) · [Documentation](README.md)

Version 1.2.1 improves the supervised learning process introduced in 1.2. The reason was a long, list-rich weather text: Although the first run protected the database from direct writing, it created too many sentence fragments, new relation names and individually rejected candidates.

## Improvements

- long lists are only separated between complete lines,
- smaller standard chunks with 2400 characters,
- the exact number of candidates, including proposals for relations and blocking cases.
- limited source context directly in the review menu,
- similar existing relationships as assignment aid.
- Filters after pre-validated claims, relation suggestions and lock cases,
- joint rejection of technically blocked candidates.
- auditable discarding of obsolete orders without file deletion.
- Warning errors for unchanged example placeholders in source metadata,
- additional testing of negation, strength of relations and linguistic anchoring.
- extended relation catalog for influence, measurement, research and description.

New general relations include:

```text
BEEINFLUSST          ERSCHWERT             KLASSIFIZIERT
BESTIMMT             WIRD_BESTIMMT_VON    PRAEGT
WIRD_GEPRAEGT_VON   MISST                 WIRD_GEMESSEN_MIT
ERFASST              UNTERSUCHT            BESCHREIBT
TRITT_AUF_IN         VERSTOESST_GEGEN
```

## Weather comparison

The real local test used `qwen3.5:9b`, seven chunks and an isolated review environment. A representative 1.2.1 run delivered:

```text
72 candidates in total
18 prevalidated
3 proposed new relations
51 blocked by rules
0 changes to knowledge.db
```

The numbers are not reproducible by bit due to model responses. The technical review led to a further anchor rule, which also blocks three measuring claims wrongly related to `Wetter`. The result is still not an automatic truth decision: the remaining claims must be checked in the menu.

## Operation

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --source-name "Wikipedia – Wetter" `
  --source-locator "https://de.wikipedia.org/wiki/Wetter" `
  --independence-key "de.wikipedia.org" `
  --review

.\scripts\analyze.ps1 review
```

Blocked by validation, candidates collected reject:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

Edit only proposed relations:

```powershell
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

Discard overworked job auditably:

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu analysiert"
```

## Compatibility

The SQLite Schema remains with version `1`, the review format at `nss-review/1` and the stable core protocols with their previous 1.0 identifiers. Existing NSS-1.2 review files remain readable. The additional context and proposal fields are optional.
