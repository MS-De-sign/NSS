# NSS 1.1.0 – Neural Storage System

[English](release-1.1.en.md) · [Dokumentation](README.md)

Version 1.1 benennt NeuroFS in **NSS – Neural Storage System** um und ergänzt den
stabilen 1.0-Core um eine abgesicherte lokale Ollama-Analyse.

## Neu in 1.1

- neues öffentliches Binary `nss`,
- neue Starter `scripts/nss.ps1` und `scripts/nss.sh`,
- neue `NSS_*`-Umgebungsvariablen mit NeuroFS-Fallback,
- automatische Wiederverwendung vorhandener NeuroFS-Standarddatenbanken,
- Ollama-Kandidaten mit exaktem Quellzitat,
- atomare Importsperre bei unbekannten oder ungültigen Claims,
- persistente Prüfliste bei einem blockierten Commit,
- Kontextschutz für historische und zugeschriebene Aussagen,
- kontrolliert erweiterbarer Relationskatalog,
- verpflichtende, extern festgelegte Quellenzuverlässigkeit bei Ollama-Commits.

Die SQLite-Schemaversion bleibt `1`. Vorhandene Datenbanken benötigen keine
Migration.

## Schnelltest

```powershell
.\scripts\build.ps1 -Tests
.\scripts\nss.ps1 --help
.\scripts\nss.ps1 database version
```

Beispielausgabe:

```text
NSS - Neural Storage System 1.1.0
schema_version=1 supported_schema_version=1
```

Ollama-Vorschau:

```powershell
.\scripts\analyze.ps1 text `
  "Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme." `
  --source-locator "release-test:1.1" `
  --analyzer ollama
```

```text
NSS-Ingestion preview: 2 Aussagen Vorschau
  0001: preview (2 Aussagen)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
```

## Pakete

```powershell
.\scripts\package.ps1
```

```bash
sh scripts/package.sh
```

Beispielnamen:

```text
dist\NSS-1.1.0-windows-x64.zip
dist/NSS-1.1.0-linux-x86_64.tar.gz
```

Ollama und Modelle sind nicht im Paket enthalten. Das Paket enthält den neuen
NSS-Starter sowie die alten NeuroFS-Starter als Kompatibilitätsbrücke.

## Kompatibilität

Maschinenlesbare 1.0-Protokolle werden nicht umbenannt:

```text
neurofs-analyzer/1
neurofs-learn/1
neurofs-learn-report/1
neurofs-ingest-report/1
```

So bleiben vorhandene MCP- und Analyzer-Clients nutzbar. Neue Dokumentation und
Benutzeroberflächen verwenden ausschließlich das NSS-Branding.

Das Repository ist unter `MS-De-sign/NSS` erreichbar. GitHub leitet die frühere
Adresse aus der NeuroFS-Zeit auf den neuen Namen weiter.

Details zu Prüfregeln und Relationsfreigabe stehen in
[`architecture-1.1.md`](architecture-1.1.md).
