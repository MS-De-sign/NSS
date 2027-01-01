# NSS 1.4.27 · Reuse concepts across types and review duplicates

[Deutsch](release-1.4.27.md) · [Documentation](README.md)

NSS 1.4.27 prevents generic AI claims from creating unnecessarily new `concept` nodes alongside existing, more precisely typed terms. The change concerns only the identity resolution and the controlled duplicate management. It does not automatically change any saved facts.

## Reuse a unique match during learning

An analyzer may continue to deliver neutral claims:

```json
{
  "subject_type": "concept",
  "subject_name": "Wasser",
  "relation": "ERMOEGLICHT",
  "object_type": "concept",
  "object_name": "Leben"
}
```

If an exact node `Wasser [substance]` already exists in NSS, the learning core uses its ID and type. He doesn't do a second `Wasser [concept]`. The learning report therefore shows the special type actually used.

On the other hand, there are several exact candidates, for example:

```text
8 [substance] Sauerstoff
809 [concept] Sauerstoff
```

The batch breaks off atomically. NSS does not decide whether these nodes are technically identical. The local analyzer shows the same ambiguity in `auto_review.automatic_guard` and leaves the candidate open for manual examination.

## Check existing duplicates

```powershell
.\scripts\nss.ps1 node duplicate list
```

Example output

```text
feuer  1[concept] Feuer  604[Prozess] Feuer
```

The list is read-only. The same spelling alone is not an identity decision.

## Cross-type merge with two safeguards

A normal preview is blocked for different types:

```powershell
.\scripts\nss.ps1 node merge 604 1
```

```text
merge preview source=604 target=1 cross_type=yes cross_type_allowed=no can_commit=no
```

The explicit cross-type preview is:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type
```

Only the combination with `--commit` writes:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type --commit
```

`604` is removed as a source and `1` is retained as a target including its type. The core allows the cross-type approval only with identical normalized canonical name. Self-edges and contradictory evidence of an information object continue to block the merge.

## Compatibility and safety

- Program version: `1.4.27`
- SQLite Schema: still `1`
- Public learning, review, response and MCP protocols: unchanged
- Extract prompt: continue `nss-ollama-de-v30`
- Review prompt: continue `nss-ollama-review-de-v38`
- `node get-or-create TYPE NAME`: continue to be type-exact
- Existing databases: no automatic merge or conversion

The complete test suite checks clear reuse, atomic abortion in case of ambiguity, duplicate listing, cross-type preview, explicit commit and the previous merge protection rules.
