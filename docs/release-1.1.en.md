# NSS 1.1.0 · Ollama integration and compatibility

[Deutsch](release-1.1.md) · [Documentation](README.md)

Version 1.1 renames NeuroFS to **NSS – Neural Storage System** and adds a secure local Ollama analysis to the stable 1.0 core.

## New in 1.1

- new public binary `nss`,
- new launcher `scripts/nss.ps1` and `scripts/nss.sh`,
- new `NSS_*` environment variables with NeuroFS fallback,
- automatic reuse of existing NeuroFS standard databases,
- Ollama Candidates with exact source quotation,
- atomic import ban on unknown or invalid claims.
- persistent review file with a blocked commit,
- Contextual protection for historical and ascribed claims,
- controlled extensible relation catalog,
- mandatory, externally defined source reliability at Ollama commits.

The SQLite Schema version remains `1`. Existing databases do not require migration.

## Quick test

```powershell
.\scripts\build.ps1 -Tests
.\scripts\nss.ps1 --help
.\scripts\nss.ps1 database version
```

Example output

```text
NSS - Neural Storage System 1.1.0
schema_version=1 supported_schema_version=1
```

Ollama Preview:

```powershell
.\scripts\analyze.ps1 text `
  "Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme." `
  --source-locator "release-test:1.1" `
  --analyzer ollama
```

```text
NSS ingestion preview: 2 claims Vorschau
  0001: preview (2 claims)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
```

## Packages

```powershell
.\scripts\package.ps1
```

```bash
sh scripts/package.sh
```

Example names:

```text
dist\NSS-1.1.0-windows-x64.zip
dist/NSS-1.1.0-linux-x86_64.tar.gz
```

Ollama and models are not included in the package. The package includes the new NSS-lancher as well as the old NeuroFS-lancher as a compatibility bridge.

## Compatibility

Machine-readable 1.0 protocols are not renamed:

```text
neurofs-analyzer/1
neurofs-learn/1
neurofs-learn-report/1
neurofs-ingest-report/1
```

Thus, existing MCP and Analyzer clients remain usable. New documentation and user interfaces only use NSS branding.

The repository is available under `MS-De-sign/NSS`. GitHub forwards the previous address from the NeuroFS period to the new name.

Details of validation rules and relationship approval are given in [`architecture-1.1.en.md`](architecture-1.1.en.md).
