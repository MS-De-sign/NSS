# NeuroFS 0.8 · Resolve concepts, inspect aliases and merge duplicates

[Deutsch](architecture-0.8.md) · [Documentation](README.md)

Version 0.8 separates three operations that must not be confused:

1. **Normalization** finds harmless spelling variants of the same name.
2. **Alias resolution** follows an explicitly stored assignment.
3. **Merging** modifies node identities and always needs a previously visible plan as well as `--commit`.

Common neighbors, similar names or a recall path never automatically trigger an alias or merge operation.

## Correction in 0.8.1

Early Windows imports could store individual names as Windows 1252 bytes in SQLite, although the column is used as `TEXT`. Thus, for example, two nodes both looked like `Wärme`, but had different internal bytes:

```text
57 E4 72 6D 65       Windows-1252
57 C3 A4 72 6D 65    UTF-8
```

0.8.1 validates UTF-8 sequences and converts only invalid single bytes using the Windows 1252 table. Already correct UTF-8 is maintained bytes accurate. When opening, all resolution keys are recalculated deterministically, so that such duplicates become visible in the audit. JSON outputs convert old names for the display, but change the saved node only after an explicit `node repair ... --commit`. The field `encoding_issue` distinguishes `legacy-windows-1252` from already valid but double decoded `utf8-mojibake`.

## Resolution

`resolution_key` complements the historical identity key. It trims the name, unifies internal spaces, treats ASCII without case-sensitive and takes into account German Unicode variants such as `Ä`/`ä`, `Ö`/`ö`, `Ü`/`ü` and `ẞ`/`ß`. He doesn't do any stemming or phonetic resemblance.

```powershell
.\scripts\neurofs.ps1 node resolve "WÄRME"
.\scripts\neurofs.ps1 node resolve "Bank" --type concept
```

The output does not contain any, one or more candidates. Several candidates are a regular result and not an invitation to merge automatically.

## Aliases

Singular, plural, abbreviations, synonyms and historical spellings can be assigned to an existing node in a controlled manner:

```powershell
.\scripts\neurofs.ps1 node alias add 3 "Wärmen" --kind inflection
.\scripts\neurofs.ps1 node alias add 3 "Hitzeenergie" --kind synonym
.\scripts\neurofs.ps1 node alias list 3
```

An alias doesn't make an edge. It does not change weight or confidence and is not considered a source evidence. When an alias refers to several nodes of the same type, `get-or-create` cancels with an ambiguity message.

MCP provides the same secure basic operations over `neurofs_resolve`, `neurofs_alias_add` and `neurofs_hygiene_audit`. Repairs and merges remain deliberately CLI operations with visible preview.

## Encoding repair

0.8.1 detects invalid single Windows 1252 bytes as well as a small, deterministic list more frequently UTF-8/Windows 1252 misinterpretations, for example `WÃ¤rme` → `Wärme`. The global test is read-only:

```powershell
.\scripts\neurofs.ps1 node repair list
.\scripts\neurofs.ps1 node repair 424
```

Only the following form writes:

```powershell
.\scripts\neurofs.ps1 node repair 424 --commit
```

If no corrected node exists, the same node is renamed and the old spelling is given as `encoding`-alias. If the corrected node already exists, the repair plans a controlled merge.

## Controlled merges

A manually confirmed identity decision can be planned independently of the coding repair:

```powershell
.\scripts\neurofs.ps1 node merge 424 3
.\scripts\neurofs.ps1 node merge 424 3 --commit
```

The first call shows affected edges, duplicates, self-edges and evidence conflicts. A commit is only allowed if:

- both nodes have the same type or a cross-type merge with `--allow-cross-type` has been explicitly approved,
- a cross-type merge has exactly the same normalized canonical name,
- no existing relationship between them to a forbidden self-edge would,
- double edges do not bear incompatible evidence of the same information object.

In the commit, outgoing and incoming edges are turned to the target node. The same edges are consolidated and their independent evidence records are retained. The old display name and existing aliases switch to the target node. Only then will the source node be deleted within the same transaction.

NSS 1.4.27 initially supplements a write-only inventory:

```powershell
.\scripts\nss.ps1 node duplicate list
```

Cross-type merger requires two separate explicit decisions:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type --commit
```

The first line is still just a preview. The target node `1` and its type are retained in the commit. NSS never merges the matches of the duplicate list independently.

## Boundaries

- General Unicode normalization according to NFC/NFKC is not yet included without additional library.
- German flexion is not automatically advised. A false plural alias would be a false statement of identity and must therefore be curated.
- Semantic similarity and automatic synonym recognition are not part of 0.8.
- Time-dependent identities and context-dependent aliaspaces follow only after 1.0.

## Practical example: Finding spelling, not guessing identity

```powershell
.\scripts\neurofs.ps1 node get-or-create concept "Wärme"
.\scripts\neurofs.ps1 node get-or-create concept "  WÄRME  "
```

Both commands deliver the same node and retain `Wärme` as display names. On the other hand, a synonym is only dissolved after an explicit assignment:

```powershell
.\scripts\neurofs.ps1 node alias add 2 Hitzeenergie --kind synonym
.\scripts\neurofs.ps1 node resolve Hitzeenergie --type concept
```

```text
status=resolved  id=2  type=concept  name=Wärme  matched_by=alias
```

`Heizung` and `Feuer` are not merged even if both are connected to heat. Only `node merge QUELLE ZIEL --commit` or, in the case of different types, `--allow-cross-type` may carry out a previously tested, manually confirmed identity decision.
