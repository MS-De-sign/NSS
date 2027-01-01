# NSS 1.2.0 · Manual review and atomic save

[Deutsch](release-1.2.md) · [Documentation](README.md)

Version 1.2 introduces a supervised learning process. Analyzer candidates are initially collected in a separate review file. A terminal menu allows each claim to be allowed, edited, assigned to a known relation, rejected or left open for later. Only the final confirmation writes approved knowledge.

## Quick test

Windows:

```powershell
.\scripts\build.ps1 -Tests
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Heizung erzeugt Wärme." --review
.\scripts\analyze.ps1 review
```

Linux:

```bash
sh scripts/build.sh --tests
sh scripts/analyze.sh text "Feuer erzeugt Wärme. Heizung erzeugt Wärme." --review
sh scripts/analyze.sh review
```

Sample output in the menu:

```text
Decision 1 of 2 · c0001-claim-0001
Feuer --ERZEUGT--> Wärme
[1] Allow  [2] Edit  [3] Reject  [4] Later  [Q] Quit
```

After two decisions:

```text
All candidates have a decision.
Learn atomically now? y/N: y
Source reliability 0..1: 0.85
Saved 1 approved claims.
```

The example assumes that a claim was allowed and one was rejected.

## Security limits

- `--review` does not write in `knowledge.db` before the final confirmation.
- Decisions can be saved and continued later.
- Unconfirmed identity relationships remain blocked.
- A new relationship requires an additional global confirmation.
- Up to 500 permitted claims are stored as an atomic batch.
- A repeated conclusion is idempotent.
- The full raw text is not stored in the review file.

## Compatibility

The SQLite scheme remains in version `1`. The stable identifiers such as `neurofs-learn/1`, launcher and environment variables from NeuroFS 1.0 remain unchanged. The direct `--commit` path from NSS 1.1 continues to work for existing automations. The new recommended human learning path is:

```text
--review → review menu → atomic commit
```

The review file uses the new identifier `nss-review/1` separately.

## Documentation

- [Manual review and commands](architecture-1.2.en.md)
- [Local Ollama analyzer](architecture-1.1.en.md)
- [CLI reference with examples](cli-1.0.en.md)
- [Database schema](database-schema.en.md)
- [Version History](version-history.en.md)
