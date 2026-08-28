# NSS – Neural Storage System

**Aktueller Stand: 1.3.1**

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

Das Projekt hieß bis Version 1.0 **NeuroFS**. NSS 1.3.1 übernimmt vorhandene
NeuroFS-Datenbanken und hält die alten Starter, Umgebungsvariablen und stabilen
1.0-Protokollkennungen als Kompatibilitätsbrücke verfügbar.

## Was Version 1.3.1 enthält

- beschleunigte Auto-Prüfung ausschließlich vorvalidierter Aussagen,
- kompakte Prüfantworten in Paketen von höchstens acht Kandidaten,
- begrenzte Ollama-Ausgabelänge gegen endlose strukturierte Antworten,
- automatische einmalige Wiederholung unvollständiger JSON-Antworten,
- automatische Unterteilung eines zu ausgabereichen Textabschnitts,
- textlängenabhängige Obergrenze für die Zahl extrahierter Claims,
- fortsetzbarer Zwischenstand nach jedem vollständig analysierten Abschnitt,
- sichtbarer Fortschritt für Extraktion und Zweitprüfung je Textabschnitt,
- optionale lokale Zweitprüfung vorvalidierter Ollama-Kandidaten,
- automatische Freigabe nur bei unverändertem Wissenssatz, vollständigem Beleg und
  sehr hoher Prüfsicherheit,
- deterministische Richtungs- und Rollenprüfung für besonders fehleranfällige
  Relationen wie Ortsangabe, Empfehlung und Zweck,
- Sperren für vage Verweise, ungeteilte Listen und eingebettete Beispiele,
- konservative Singular-/Plural-Erkennung für doppelte Kandidaten desselben Imports,
- automatische Ablehnung eindeutig falscher oder doppelter Kandidaten,
- manuelle Auswahl nur noch für unsichere, widersprüchliche oder zu ändernde Aussagen,
- getrennt wählbares Ollama-Modell für Extraktion und Prüfung,
- listen- und zeilenbewusste Aufteilung langer Quellen,
- zusätzlicher Bedeutungs-, Negations- und Beleganker-Schutz,
- sichtbarer Quellkontext und Vorschläge aus dem vorhandenen Relationskatalog,
- Filter sowie Sammelablehnung bereits technisch gesperrter Kandidaten,
- nachvollziehbar verworfene Review-Aufträge ohne Dateilöschung,
- korrekte Kandidatenzahlen getrennt nach Review-Kategorie,
- manuelle Lernprüfung als leicht bedienbares Auswahlmenü im Terminal,
- getrennte Entscheidungen für jeden vorgeschlagenen Wissenssatz,
- Erlauben, Bearbeiten, Zuordnen, Ablehnen und Zurückstellen,
- fortsetzbare Prüfaufträge ohne Änderung der Wissensdatenbank,
- abschließendes atomares Lernen aller freigegebenen Aussagen,
- maschinenlesbare Befehle für Skripte und andere Programme,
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
git clone https://github.com/MS-De-sign/NSS.git
cd NSS
```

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

Beispielausgabe, gekürzt:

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

Anschließend wird eine Textdatei für die manuelle Prüfung vorbereitet:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
```

Für große Textmengen kann NSS die eindeutigen Fälle vorher lokal aussortieren:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Beispielausgabe, gekürzt:

```text
NSS-Ingestion review_required: 3 Kandidaten nicht gespeichert; Prüfung erforderlich
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Das Auswahlmenü zeigt danach jede Aussage einzeln:

```powershell
.\scripts\analyze.ps1 review
```

```text
Entscheidung 1 von 3 · c0001-claim-0001
Beleg: „Feuer erzeugt Wärme.“
Feuer --ERZEUGT--> Wärme
[1] Erlauben  [2] Bearbeiten  [3] Ablehnen  [4] Später  [Q] Beenden
```

Bei `--auto-review` sind sichere Kandidaten in der Prüfliste bereits entschieden;
das Menü zeigt nur die verbleibenden Zweifelsfälle. NSS speichert Entscheidungen
sofort in der Prüfliste, aber noch nicht als Wissen.
Der Auftrag kann daher beendet und später fortgesetzt werden. Erst nachdem alle
Kandidaten entschieden wurden, fragt das Menü nach Quellenzuverlässigkeit und einer
abschließenden Bestätigung. Die freigegebenen Aussagen werden dann gemeinsam in
einer Transaktion gelernt.

Taucht eine unbekannte Relation auf, kann sie einer vorhandenen Relation zugeordnet,
bearbeitet, abgelehnt oder nach einer zusätzlichen globalen Bestätigung in den
Relationskatalog aufgenommen werden. Eine unbestätigte Identitätsbehauptung wie
`Heizung IST Feuer` bleibt auch im Menü technisch gesperrt.

Für bestehende automatisierte Abläufe bleibt `--commit` kompatibel. Dieser direkte
Pfad speichert ausschließlich vollständig validierte Batches und blockiert den
gesamten Import, sobald eine Prüfung nötig ist. Für menschlich beaufsichtigtes
Lernen ist `--review` der empfohlene Weg.

Ein blockierter direkter Import sieht beispielsweise so aus:

```text
NSS-Ingestion review_required: 1 Kandidat nicht gespeichert; Prüfung erforderlich
  0001: review_required (1 Kandidat, 0 vorvalidiert)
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
`neurofs-answer/1` und verwandte 1.0-IDs bleiben in 1.3 absichtlich stabil. Eine
Umbenennung dieser IDs würde bestehende Clients ohne fachlichen Nutzen brechen.

## Dokumentation

Die ausführliche Dokumentation befindet sich unter [`docs/`](docs/):

- [Dokumentationsübersicht](docs/README.md)
- [Installation und erste Schritte](docs/getting-started.md)
- [CLI-Befehle mit Beispielen](docs/cli-1.0.md)
- [Lokale automatische Vorprüfung in NSS 1.3.1](docs/architecture-1.3.md)
- [Manuelle Lernprüfung in NSS 1.2.1](docs/architecture-1.2.md)
- [Abgesicherte lokale Ollama-Analyse](docs/architecture-1.1.md)
- [Architektur des stabilen 1.0-Cores](docs/architecture-1.0.md)
- [Lern- und Abrufschnittstellen](docs/api-1.0.md)
- [Datenbankschema](docs/database-schema.md)
- [NSS-1.2.1-Release](docs/release-1.2.1.md)
- [NSS-1.3-Release](docs/release-1.3.md)
- [NSS-1.3.1-Release](docs/release-1.3.1.md)
- [Versionsverlauf](docs/version-history.md)

## Projektstatus

NSS 1.3.1 ist eine stabile experimentelle Basis, aber kein Wahrheitsautomat. Ziel ist
ein kleiner, schneller und überprüfbarer Wissensspeicher, dessen Quellen, Aussagen,
Widersprüche und Aktivierungspfade Menschen und Programme nachvollziehen können.

SQLite ist gemeinfrei. Die eingebundene Amalgamation stammt von
[sqlite.org](https://sqlite.org/download.html).
