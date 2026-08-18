# NSS – Neural Storage System

**Aktueller Stand: 1.1.0**

> Eine assoziative Speicherarchitektur, die von neuronalen Netzwerken inspiriert
> ist, speichert Daten nicht über feste Speicheradressen, sondern über deren Inhalt
> und neuronale Verbindungen.

NSS ist ein experimenteller, lokaler Wissensspeicher. Begriffe werden als Nodes und
belegte, gerichtete Beziehungen als Edges gespeichert. So entstehen zunächst auch
voneinander getrennte Wissensbereiche, die erst durch spätere Quellen verbunden
werden.

```text
Feuer ──ERZEUGT────────> Wärme <────────ERZEUGT── Heizung

Baum ──BESTEHT_AUS────> Stamm
  └────BENOETIGT──────> Wasser
```

Dass `Feuer` und `Heizung` beide Wärme erzeugen, macht sie nicht identisch. Und ein
neuer Bereich über Bäume benötigt keinerlei Verbindung zu Feuer. NSS folgt damit
einem offenen Weltmodell: neue Themen und neue Konzepte sind jederzeit zulässig.

Das Projekt hieß bis Version 1.0 **NeuroFS**. NSS 1.1 übernimmt vorhandene
NeuroFS-Datenbanken und hält die alten Starter, Umgebungsvariablen und stabilen
1.0-Protokollkennungen als Kompatibilitätsbrücke verfügbar.

## Was Version 1.1 enthält

- lokaler Ollama-Analyzer für vollständige `.txt`-Dateien,
- automatische, deterministische Aufteilung langer Texte,
- exaktes Quellzitat zu jedem Ollama-Claim,
- geschlossener Katalog für automatisch speicherbare Relationen,
- Prüfliste statt Datenbankänderung bei unbekannten oder fehlerhaften Claims,
- Kontextschutz für historische, theoretische, philosophische und angebliche Aussagen,
- kontrollierte Freigabe neuer Relationstypen,
- atomare Blockierung eines Imports, sobald eine Prüfung erforderlich ist,
- neues Binary `nss` und neue Starter `nss.ps1` beziehungsweise `nss.sh`,
- kompatibler Zugriff auf vorhandene NeuroFS-Daten.

Ein Sprachmodell darf nur Kandidaten erzeugen. Quellenkennung, Inhaltshash,
Reliability, Identitätsregeln und die endgültige Schreibentscheidung kontrolliert
NSS.

## Schnellstart

Benötigt werden CMake ab 3.20, ein C++17-Compiler, Python 3 und Git. SQLite ist im
Repository enthalten.

```bash
git clone https://github.com/MS-De-sign/NeuroFS.git
cd NeuroFS
```

Der Repositoryname und die URL bleiben bis zu einer getrennten GitHub-Umbenennung
unverändert.

Windows:

```powershell
.\scripts\build.ps1 -Tests
.\scripts\nss.ps1 database version
```

Linux:

```bash
sh scripts/build.sh --tests
sh scripts/nss.sh database version
```

Beispielausgabe:

```text
schema_version=1 supported_schema_version=1
```

Neue Standarddatenbanken liegen unter Windows in
`%LOCALAPPDATA%\NSS\knowledge.db` und unter Linux in
`${XDG_DATA_HOME:-$HOME/.local/share}/nss/knowledge.db`. Existiert nur der alte
NeuroFS-Pfad, verwendet NSS automatisch diese Datenbank weiter.

## Wissen manuell anlegen und abrufen

```powershell
.\scripts\nss.ps1 node get-or-create concept Feuer
.\scripts\nss.ps1 node get-or-create concept "Wärme"
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
.\scripts\nss.ps1 recall 1 --depth 2
```

Beispielausgabe, gekürzt:

```text
node 1 [concept] Feuer
node 2 [concept] Wärme
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
2  concept  Wärme  ->ERZEUGT  score=0.9  depth=1
```

## Vollständige Texte lokal analysieren

Das empfohlene lokale Modell wird einmalig mit Ollama geladen:

```powershell
ollama pull qwen3.5:9b
```

Anschließend wird eine Textdatei zunächst nur geprüft:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

Ein vollständig sicherer Abschnitt erscheint beispielsweise so:

```text
NSS-Ingestion preview: 3 Aussagen Vorschau
  0001: preview (3 Aussagen)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
    Feuer --BENOETIGT--> Sauerstoff
```

Erst der bestätigte Aufruf schreibt:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --source-reliability 0.85 `
  --commit
```

Taucht eine unbekannte Relation oder ein kontextloser Claim auf, speichert NSS
nichts und erzeugt eine Prüfliste:

```text
NSS-Ingestion review_required: 0 Aussagen nicht gespeichert; Prüfung erforderlich
  0001: review_required (0 Aussagen)
    RELATIONSVORSCHLAG: Biene --BESTAEUBT--> Blüte
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Nach fachlicher Freigabe kann ein kurzer neuer Relationstyp in den Laufzeitkatalog
aufgenommen werden:

```powershell
.\scripts\nss.ps1 relation add BESTAEUBT `
  --family biological `
  --base BESTAEUBT `
  --inverse WIRD_BESTAEUBT_VON `
  --description "Überträgt Pollen auf eine Blüte" `
  --commit
```

```text
added relation BESTAEUBT family=biological base=BESTAEUBT
```

Danach kann derselbe Text erneut analysiert werden. Unbegrenzte neue Konzepte sind
immer erlaubt; kontrolliert wird nur, ob eine Beziehung belegt, atomar, gerichtet
und semantisch verständlich ist.

## Kompatibilität mit NeuroFS 1.0

Bevorzugte neue Namen:

```text
nss / nss.exe
scripts/nss.ps1
scripts/nss.sh
NSS_BIN, NSS_DB, NSS_PYTHON, NSS_ACTIVITY_DIR
```

Weiterhin akzeptierte alte Namen:

```text
neurofs / neurofs.exe
scripts/neurofs.ps1
scripts/neurofs.sh
NEUROFS_BIN, NEUROFS_DB, NEUROFS_PYTHON, NEUROFS_ACTIVITY_DIR
```

Die maschinenlesbaren Protokollkennungen `neurofs-learn/1`,
`neurofs-answer/1` und verwandte 1.0-IDs bleiben in 1.1 absichtlich stabil. Eine
Umbenennung dieser IDs würde bestehende Clients ohne fachlichen Nutzen brechen.

## Dokumentation

Die ausführliche Dokumentation befindet sich unter [`docs/`](docs/):

- [Dokumentationsübersicht](docs/README.md)
- [Installation und erste Schritte](docs/getting-started.md)
- [CLI-Befehle mit Beispielen](docs/cli-1.0.md)
- [Abgesicherte lokale Ollama-Analyse](docs/architecture-1.1.md)
- [Architektur des stabilen 1.0-Cores](docs/architecture-1.0.md)
- [Lern- und Abrufschnittstellen](docs/api-1.0.md)
- [Datenbankschema](docs/database-schema.md)
- [NSS-1.1-Release](docs/release-1.1.md)
- [Versionsverlauf](docs/version-history.md)

## Projektstatus

NSS 1.1 ist eine stabile experimentelle Basis, aber kein Wahrheitsautomat. Ziel ist
ein kleiner, schneller und überprüfbarer Wissensspeicher, dessen Quellen, Aussagen,
Widersprüche und Aktivierungspfade Menschen und Programme nachvollziehen können.

SQLite ist gemeinfrei. Die eingebundene Amalgamation stammt von
[sqlite.org](https://sqlite.org/download.html).
