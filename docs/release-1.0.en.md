# NeuroFS 1.0.0 · Build packages, verify checksums and start NSS

[Deutsch](release-1.0.md) · [Documentation](README.md)

NeuroFS 1.0.0 completes the first stable core phase. The release includes database security, atomic learning operations, stable AI interfaces, comprehensible answers, reproducible benchmarks and a complete end-to-end test. Embeddings, a built-in language model, FUSE, blob store and automatic identity decisions remain explicitly outside 1.0.

## Create release packages

Windows:

```powershell
.\scripts\package.ps1
```

The command first builds and tests the project and then creates, for example:

```text
dist\NeuroFS-1.0.0-windows-x64.zip
dist\NeuroFS-1.0.0-windows-x64.zip.sha256
```

Linux:

```bash
sh scripts/package.sh
```

Result, for example:

```text
dist/NeuroFS-1.0.0-linux-x86_64.tar.gz
dist/NeuroFS-1.0.0-linux-x86_64.tar.gz.sha256
```

`--skip-build` and `-SkipBuild` are intended for a successful core. An existing package path of the same name is rejected instead of overwritten.

## Package contents

The packages are runtime packages and contain only:

- the compiled NeuroFS core,
- `VERSION` and README,
- Operating and architectural documentation.
- Core-, Analyzer-, Answer-, MCP- and Visualizer-launcher,
- the required Python tools,
- the static visualization files.

Not included are source code, tests, compiler files, git metadata, local configurations, databases, WAL files, activity tracks, ingestion states, Python caches or login data. `tests/package_tests.py` controls this positive and negative list, the SHA-256 checksum, the packaged core and the packaged MCP server.

## Run the unpacked application

Windows PowerShell:

```powershell
.\scripts\neurofs.ps1 database version
.\scripts\neurofs.ps1 database check --full
.\scripts\start-mcp.ps1
.\scripts\start-visualizer.ps1
```

Linux:

```bash
sh scripts/neurofs.sh database version
sh scripts/neurofs.sh database check --full
sh scripts/start-mcp.sh
sh scripts/start-visualizer.sh
```

By default, knowledge database remains outside the package under `%LOCALAPPDATA%\NeuroFS\knowledge.db` and `${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/knowledge.db` respectively. A separate path can be set with `NEUROFS_DB`.

## Release checks

A 1.0.0 acroval requires:

- all C++, CLI, MCP, Ingestion, Response, Activation, Migration and Visualizer tests,
- the atomic Learn Batch test,
- Database administration and restore tests,
- the small automatic benchmark,
- the solid fire-end-to-end test,
- the package test on the respective platform,
- `git diff --check` without errors,
- a successful Ubuntu-CI run after the push.

The local Windows test cannot replace the future GitHub Ubuntu version. The release is only fully confirmed across platforms if the already configured Linux-CI has successfully executed the same test and package path.

## Verify the package and start NSS for the first time

Windows calculates the checksum independently after the package construction:

```powershell
Get-FileHash .\dist\NeuroFS-1.0.0-windows-x64.zip -Algorithm SHA256
Get-Content .\dist\NeuroFS-1.0.0-windows-x64.zip.sha256
```

Both hash values must be identical. After unpacking:

```powershell
cd .\NeuroFS-1.0.0-windows-x64
.\scripts\neurofs.ps1 database version
.\scripts\neurofs.ps1 database check --full
```

Example output

```text
schema_version=1 supported_schema_version=1
database check passed: mode=full schema=1 foreign_key_violations=0
```

A default database that is not yet available will be created outside the program folder when the first core call is made. The package itself remains free of user data.
