# NSS 1.3.0 · Automatic preliminary decisions

[Deutsch](release-1.3.md) · [Documentation](README.md)

Version 1.3 reduces the effort required to learn large amounts of text. An optional second Ollama run checks all extracted sentences of knowledge directly on the original text. Clear cases are pre-decided in the review file. Only doubt cases appear in the manual menu.

## New

- `--auto-review` for a conservative local second review.
- optional separate model over `--ollama-review-model`.
- a limit of more than `--auto-review-threshold`, standard `0.98`.
- re-deterministic review of corrected supporting evidence.
- Protection against automatic changes in meaning, contradictions and loss of context.
- automatic rejection of exact duplicates within an import.
- separate counters for automatically confirmed, automatically rejected and open.
- Full integration into the reusable review file.

## Quick test

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:27b `
  --ollama-timeout 600 `
  --auto-review `
  --review
```

Sample output, shortened:

```text
0001: preview (12 candidates, 8 auto-accepted, 2 auto-rejected, 2 pending)
Local automatic review: 8 accepted, 2 rejected, 2 pending
```

After that:

```powershell
.\scripts\analyze.ps1 review
```

Only open points are decided manually. The database changes only after the final confirmation of the atomic learning process.

## Compatibility

- The SQLite Schema remains version `1`.
- Existing NSS-1.2 review files remain readable.
- The previous manual `--review` run remains standard.
- `--auto-review` is only permitted with `--analyzer ollama --review`.
- The stable `neurofs-*/1` protocol identifiers remain unchanged.

The complete rules and limits describe [architecture-1.3.md](architecture-1.3.en.md).
