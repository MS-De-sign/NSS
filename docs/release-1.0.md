# NeuroFS 1.0.0 – Release und Laufzeitpakete

[English](release-1.0.en.md) · [Dokumentation](README.md)

NeuroFS 1.0.0 schließt die erste stabile Core-Phase ab. Das Release umfasst
Datenbanksicherheit, atomare Lernoperationen, stabile KI-Schnittstellen,
nachvollziehbare Antworten, reproduzierbare Benchmarks und einen vollständigen
End-to-End-Test. Embeddings, ein eingebautes Sprachmodell, FUSE, Blob-Store und
automatische Identitätsentscheidungen bleiben ausdrücklich außerhalb von 1.0.

## Releasepakete erstellen

Windows:

```powershell
.\scripts\package.ps1
```

Der Befehl baut und testet zuerst das Projekt und erzeugt anschließend beispielsweise:

```text
dist\NeuroFS-1.0.0-windows-x64.zip
dist\NeuroFS-1.0.0-windows-x64.zip.sha256
```

Linux:

```bash
sh scripts/package.sh
```

Ergebnis beispielsweise:

```text
dist/NeuroFS-1.0.0-linux-x86_64.tar.gz
dist/NeuroFS-1.0.0-linux-x86_64.tar.gz.sha256
```

`--skip-build` beziehungsweise `-SkipBuild` ist nur für einen bereits erfolgreich
gebauten und getesteten Core vorgesehen. Ein vorhandener gleichnamiger Paketpfad
wird abgelehnt statt überschrieben.

## Paketinhalt

Die Pakete sind Laufzeitpakete und enthalten ausschließlich:

- den kompilierten NeuroFS-Core,
- `VERSION` und README,
- Bedien- und Architekturdokumentation,
- Core-, Analyzer-, Antwort-, MCP- und Visualizer-Starter,
- die benötigten Python-Werkzeuge,
- die statischen Visualizer-Dateien.

Nicht enthalten sind Quellcode, Tests, Compilerdateien, Git-Metadaten, lokale
Konfigurationen, Datenbanken, WAL-Dateien, Aktivitätsspuren, Ingestion-Zustände,
Python-Caches oder Zugangsdaten. `tests/package_tests.py` kontrolliert diese
Positiv- und Negativliste, die SHA-256-Prüfsumme, den paketierten Core und den
paketierten MCP-Server.

## Verwendung des entpackten Pakets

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

Standardmäßig bleibt die Wissensdatenbank außerhalb des Pakets unter
`%LOCALAPPDATA%\NeuroFS\knowledge.db` beziehungsweise
`${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/knowledge.db`. Ein eigener Pfad kann
mit `NEUROFS_DB` gesetzt werden.

## Release-Gates

Eine 1.0.0-Freigabe erfordert:

- sämtliche C++-, CLI-, MCP-, Ingestion-, Antwort-, Aktivierungs-, Migrations- und
  Visualizer-Tests,
- den atomaren Learn-Batch-Test,
- Datenbankadministrations- und Restore-Tests,
- den kleinen automatischen Benchmark,
- den festen Feuer-End-to-End-Test,
- den Pakettest auf der jeweiligen Plattform,
- `git diff --check` ohne Fehler,
- einen erfolgreichen Ubuntu-CI-Lauf nach dem Push.

Der lokale Windows-Test kann die zukünftige GitHub-Ubuntu-Ausführung nicht ersetzen.
Das Release gilt plattformübergreifend erst dann als vollständig bestätigt, wenn die
bereits konfigurierte Linux-CI denselben Test- und Paketpfad erfolgreich ausgeführt
hat.

## Praxisbeispiel: Paket verifizieren und erstmals starten

Windows berechnet nach dem Paketbau die Prüfsumme unabhängig erneut:

```powershell
Get-FileHash .\dist\NeuroFS-1.0.0-windows-x64.zip -Algorithm SHA256
Get-Content .\dist\NeuroFS-1.0.0-windows-x64.zip.sha256
```

Beide Hashwerte müssen identisch sein. Nach dem Entpacken:

```powershell
cd .\NeuroFS-1.0.0-windows-x64
.\scripts\neurofs.ps1 database version
.\scripts\neurofs.ps1 database check --full
```

Beispielausgabe:

```text
schema_version=1 supported_schema_version=1
database check passed: mode=full schema=1 foreign_key_violations=0
```

Eine noch nicht vorhandene Standarddatenbank wird beim ersten Core-Aufruf außerhalb
des Programmordners angelegt. Das Paket selbst bleibt frei von Benutzerdaten.
