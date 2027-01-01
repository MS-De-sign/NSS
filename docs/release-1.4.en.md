# NSS 1.4.0 · Read-only memory comparison

[Deutsch](release-1.4.md) · [Documentation](README.md)

NSS 1.4 supplements the local learning process with a controlled comparison with the already stored knowledge graph. The first extraction remains independent. Only pre-validated candidates receive a small read-only memory clip.

## Changes

- internal protocol `nss-memory-context/1`.
- exact resolution via existing node names and curated aliases,
- Detection of an already stored equal-directed relation,
- Evidence counting by independent sources and recognition of the same Independence Group.
- no more than eight adjacent edges per candidate as a classification aid.
- second AI classifies candidates separately from their source test,
- new report counters for new, confirming, contradicting, connected, alias and unclear,
- Contradictions, aliases and unclear comparisons remain manual,
- `--no-memory-context` for reproducible comparison runs,
- existing knowledge cannot create an unencumbered claim, identity or new edge.
- new controlled standard relationships and hardened evidence, list and modality protection from the real climate knowledge runs,
- visible total duration for analysis and local testing,
- Unchanged SQLite Schema version and compatible core interfaces.

## Quick test

First, existing knowledge is built up as usual. After that:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

The database is not changed during analysis and memory check. Only the later expressly confirmed review conclusion writes permitted documents atomically.

## Upgrade

Existing NSS and NeuroFS databases can be opened unchanged. Only missing entries of the relations catalog are added at program start. Tables and stable protocol versions remain the same.
