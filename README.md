# NeuroFS 0.8.1 Core

NeuroFS ist ein lokaler, KI-unabhängiger C++17-Graphspeicher mit SQLite-Backend.
Nodes besitzen eine stabile Identität; gerichtete Edges speichern typisierte
Relationen, Gewicht, Confidence und Zugriffsmetadaten. Quellenbelegte Unterstützung
und Widerspruch verändern die Werte, ohne jemals Node-Identitäten zu verschmelzen.

Version 0.8.1 ergänzt die sichere Erkennung alter Windows-1252-Textbytes. Bestehende
Auflösungsschlüssel werden beim Öffnen aktualisiert, JSON-Ausgaben bleiben gültiges
UTF-8 und das Hygiene-Audit kann Altdaten wie den früheren Wärme-Node als
Reparatur- oder Merge-Kandidaten anzeigen. Es schreibt weiterhin nicht automatisch.

Version 0.8 ergänzte sichere Konzeptauflösung, ausdrücklich kuratierte Aliasse und
kontrollierte Datenreparatur. Unicode-Schreibvarianten lassen sich auflösen;
Synonyme und Flexionsformen werden nicht geraten, sondern einem Node nachvollziehbar
zugeordnet. Reparaturen und Identitätszusammenführungen zeigen standardmäßig nur
einen Plan und schreiben erst mit `--commit`.

Version 0.7 ergänzte einen semantischen Relationskatalog. Grammatische Varianten wie
`KÖNNEN_VERURSACHEN` und `KANN_VERURSACHEN` werden vereinheitlicht, während der
Bedeutungsunterschied zwischen `VERURSACHT` und `KANN_VERURSACHEN` erhalten bleibt.
Version 0.6 ergänzte eine nachvollziehbare Frage-Antwort-Schicht. Fragen wie
`Was ist Feuer?` werden auf vorhandene Nodes aufgelöst und aus direkten belegten
Aussagen sowie klar getrennten indirekten Assoziationspfaden beantwortet. Die
KI-unabhängige Text-Ingestion aus 0.5, Größenmessung, Wartung, JSON-CLI und der lokale
MCP-Server bleiben erhalten.

## Neu in 0.8.1

- Prüfung jeder gespeicherten Zeichenfolge auf gültige UTF-8-Sequenzen.
- Gezielte Konvertierung einzelner alter Windows-1252-Bytes nach UTF-8.
- Aktualisierung bereits vorhandener `resolution_key`-Werte beim Datenbankstart.
- Gültige UTF-8-JSON-Ausgabe auch vor einer bestätigten Datenreparatur.
- Ungültige Altbytes werden bei einer Reparatur nicht als defekter Alias erhalten.

Die Funktionen aus 0.8 bleiben erhalten:

- Unicode-fähiger Auflösungsschlüssel zusätzlich zum kompatiblen Identitätsschlüssel.
- Explizite Node-Aliasse für Synonyme, Flexionen, Abkürzungen und Schreibvarianten.
- Mehrdeutige Aliasse bleiben als mehrere Kandidaten sichtbar.
- Aliasauflösung in `get-or-create`, Recall, Antwortschicht und MCP.
- Schreibgeschütztes Hygiene-Audit für häufige UTF-8/Windows-1252-Fehler.
- Reparatur und Node-Zusammenführung mit Vorschau und ausdrücklichem `--commit`.
- Merge-Schutz bei Typkonflikten, entstehenden Selbstkanten und unvereinbarer
  Evidenz; Kanten, Zugriffsmetadaten und Provenienz werden konsolidiert.

Die Funktionen aus 0.7 bleiben erhalten:

- Semantischer Katalog mit 41 kanonischen Relationstypen aus 16 Familien.
- Grammatische Aliasse werden vereinheitlicht, echte Bedeutungsunterschiede wie
  `VERURSACHT` und `KANN_VERURSACHEN` bleiben getrennt.
- Relationsmetadaten für Basisrelation, Modalität, Polarität, Richtung,
  Gegenrelation und Transitivität.
- Neue CLI-Befehle `relation list` und `relation describe` sowie das
  MCP-Werkzeug `neurofs_relation_catalog`.
- Lokaler interaktiver 3D-Wissensraum mit animierten Neuronen und Verbindungen,
  Suche, Typ- und Stärke-Filtern, Detailansicht und automatischer Aktualisierung.
- UTF-8- und Windows-1252-kompatible Anzeige bestehender deutscher Daten im
  Visualizer.

## Schnellstart unter Windows

PowerShell im Repository öffnen und einmal bauen:

```powershell
.\scripts\build.ps1 -Tests
```

Der Core ist kein dauerhaft laufender Server. Jeder Aufruf öffnet die Datenbank,
führt genau eine Operation aus und beendet sich wieder. Der einfachste Aufruf ist:

```powershell
.\scripts\neurofs.ps1 database stats
```

Dabei wird standardmäßig `%LOCALAPPDATA%\NeuroFS\knowledge.db` verwendet und bei
Bedarf angelegt. Die Wissensdatei liegt damit außerhalb des Git-Checkouts und bleibt
bei einem neuen Clone erhalten.
Erste Konzepte und eine Beziehung lassen sich so speichern:

```powershell
.\scripts\neurofs.ps1 node get-or-create concept Feuer
.\scripts\neurofs.ps1 node get-or-create concept "Wärme"
.\scripts\neurofs.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
.\scripts\neurofs.ps1 recall 1 --depth 2 --limit 20 --min-score 0.05
```

## Konzepte sicher auflösen und bereinigen

Die 0.8-Auflösung findet kanonische Namen und explizit hinterlegte Varianten, ohne
aus Ähnlichkeit eine Identität abzuleiten:

```powershell
.\scripts\neurofs.ps1 node resolve "WÄRME" --type concept
.\scripts\neurofs.ps1 node alias add 3 "Wärmen" --kind inflection
.\scripts\neurofs.ps1 node alias add 3 "Hitzeenergie" --kind synonym
.\scripts\neurofs.ps1 node alias list 3
```

Mehrere Treffer bleiben mehrdeutig. In diesem Fall legt `get-or-create` keinen
neuen Node an und wählt auch keinen vorhandenen Kandidaten willkürlich aus.

Häufige Kodierungsfehler werden zunächst nur angezeigt:

```powershell
.\scripts\neurofs.ps1 node repair list
.\scripts\neurofs.ps1 node repair 424
.\scripts\neurofs.ps1 node repair 424 --commit
```

Existiert der korrigierte Node schon, wird eine kontrollierte Zusammenführung
vorgeschlagen. Auch ein manueller Merge ist ohne `--commit` reine Vorschau:

```powershell
.\scripts\neurofs.ps1 node merge 424 3
.\scripts\neurofs.ps1 node merge 424 3 --commit
```

Details und Blockierregeln stehen in
[docs/architecture-0.8.md](docs/architecture-0.8.md).

## Text analysieren und übernehmen

Die Ingestion-Schicht verändert die Datenbank standardmäßig nicht. Der erste Aufruf
zeigt nur die erkannten Aussagen:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme."
```

Erst `--commit` übernimmt die geprüften Aussagen als quellenbelegte Evidenz:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme." `
  --source-locator "notiz:feuer-1" --commit

.\scripts\analyze.ps1 file .\wissen.txt --commit
```

0.5 enthält einen absichtlich konservativen, regelbasierten deutschen Analyzer für
einfache explizite Sätze wie `erzeugt`, `benötigt`, `enthält`, `führt zu` oder
`ist mit ... verbunden`. Er demonstriert und testet den vollständigen Ablauf, ist
aber kein allgemeines Sprachmodell.

Ein externer Analyzer wird ohne Shell über einen austauschbaren Prozessadapter
angebunden:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer command `
  --analyzer-command C:\Python\python.exe `
  --analyzer-arg C:\Analyzer\extract_claims.py
```

Der Adapter erhält pro Textabschnitt ein UTF-8-JSON-Dokument über `stdin` und liefert
entweder ein Array von Aussagen oder `{ "claims": [...] }` über `stdout`. Das
Protokoll und die Sicherheitsgrenzen stehen in
[docs/architecture-0.5.md](docs/architecture-0.5.md).

## Beziehungen präzise modellieren

Der 0.7-Relationskatalog gruppiert Beziehungen nach Familie und Basisrelation und
beschreibt Modalität, Polarität, Richtung, Gegenrelation und Transitivität:

```powershell
.\scripts\neurofs.ps1 relation list
.\scripts\neurofs.ps1 relation describe KÖNNEN_VERURSACHEN
```

Beispielsweise gehören `VERURSACHT` und `KANN_VERURSACHEN` beide zur kausalen
Basisrelation `VERURSACHT`, bleiben aber getrennte Kanten. `KÖNNEN_VERURSACHEN`,
`koennen verursachen` und `KANN_VERURSACHEN` werden dagegen auf denselben
kanonischen Namen normalisiert. Der Katalog enthält außerdem Struktur-,
Abhängigkeits-, Transfer-, Vergleichs-, Raum-, Zeit- und Sicherheitsrelationen.

Inverse oder transitive Metadaten erzeugen keine neuen Fakten. Sie beschreiben nur,
wie eine belegte Kante interpretiert werden darf. Details stehen in
[docs/architecture-0.7.md](docs/architecture-0.7.md).

Abgeschlossene Analyseaufträge werden anhand von Quelle, Inhaltshash und Analyzer
wiedererkannt. Der kleine Jobstatus liegt getrennt von der Wissensdatenbank unter
`%LOCALAPPDATA%\NeuroFS\ingestion`; Rohtexte werden dort nicht gespeichert.

## Fragen aus dem Wissensnetz beantworten

Die 0.6-Antwortschicht sucht den Begriff typübergreifend und ruft seine stärksten
Beziehungen ab:

```powershell
.\scripts\ask.ps1 "Was ist Feuer?"
.\scripts\ask.ps1 "Erkläre mir, was Heizung ist" --depth 3 --limit 20
```

Direkte Kanten werden als gespeicherte Aussagen und, soweit vorhanden, mit ihren
Quellenbelegen formuliert. Mehrstufige Treffer erscheinen
separat mit dem vollständigen Pfad und dem Association Score. Sie werden ausdrücklich
nicht als Identität oder neuer Fakt behandelt. Unbekannte Begriffe werden nicht
automatisch angelegt; bei gleichen Namen verschiedener Typen fordert die Ausgabe eine
Typauswahl:

```powershell
.\scripts\ask.ps1 "Was ist Verbrennung?" --node-type process
```

`--json` liefert die Antwort, Pfade, Scores und Quellenbelege maschinenlesbar. Recall
behält sein bisheriges Metadatenverhalten: Nur Kanten der tatsächlich ausgegebenen
Bestpfade erhöhen `access_count` und `last_access`. Details stehen in
[docs/architecture-0.6.md](docs/architecture-0.6.md).

Ein anderer Datenbankpfad kann für alle Starter gesetzt werden:

```powershell
$env:NEUROFS_DB = 'D:\NeuroFS\wissen.db'
```

## Standard-Build

Voraussetzungen sind CMake 3.20+ und ein C++17-Compiler. Das Repository enthält die
offizielle SQLite-Amalgamation 3.53.4 und benötigt dafür keinen Paketdownload.

```sh
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Der Windows-Starter unterstützt als Fallback auch Zig, wenn `NEUROFS_ZIG` auf
`zig.exe` zeigt.

## CLI

Ohne `--db` wird weiterhin kompatibel `neurofs.db` im aktuellen Verzeichnis genutzt.
`--json` liefert maschinenlesbare Ausgaben.

```sh
neurofs --db knowledge.db node create person Ada
neurofs --db knowledge.db node get-or-create concept Computing
neurofs --db knowledge.db node find concept Computing
neurofs --db knowledge.db link create 1 2 pioneered --weight 2.5 --confidence 0.95
neurofs --db knowledge.db recall 1 --depth 3 --limit 20 --min-score 0.05
```

Strukturierte Evidenz kann aus beliebigen vorgeschalteten Analyzern stammen:

```sh
neurofs --db knowledge.db source get-or-create document report.pdf --independence-key publisher-a --reliability 0.9
neurofs --db knowledge.db item get-or-create 1 page-4 sha256:abc123
neurofs --db knowledge.db evidence observe 1 1 2 ERZEUGT support --confidence 0.95
neurofs --db knowledge.db evidence explain 1
```

`node get-or-create` trimmt den Identitätsschlüssel und vergleicht ihn ohne Beachtung
der ASCII-Groß-/Kleinschreibung. Der Anzeigename des zuerst angelegten Nodes bleibt
erhalten. `node create` weist normalisierte Duplikate zurück; `node find` sucht, ohne
einen fehlenden Node anzulegen.

`recall <node-id>` bleibt als Depth-1-Aufruf kompatibel. Multi-Hop-Recall traversiert
beide Richtungen, vermeidet Zyklen und liefert jeden Zielknoten nur über seinen besten
Pfad:

```text
score = Produkt(weight * confidence) * 0.85^(Tiefe - 1)
```

`--limit` und `--min-score` begrenzen die zurückgegebenen Ergebnisse. Nur Edges in
den tatsächlich zurückgegebenen Bestpfaden erhalten einmal pro Recall `last_access`
und `access_count`.

## Datenbankgröße und Wartung

NeuroFS speichert keine vollständigen PDFs, Webseiten, Bilder oder Gespräche in
SQLite. Persistiert werden nur Konzepte, Aussagen, kleine Quellenmetadaten,
Inhaltshashes und Evidenz. Damit wächst die Datei mit den erkannten Belegen, nicht mit
der Größe der Rohdateien.

```powershell
.\scripts\neurofs.ps1 database stats
.\scripts\neurofs.ps1 database optimize
.\scripts\neurofs.ps1 database optimize --vacuum
```

`stats` zeigt Mengen, Hauptdatei, WAL und potenziell rückgewinnbaren Platz.
`optimize` pflegt SQLite-Planerstatistiken. `--vacuum` schreibt die Datenbank kompakt
neu; fachliche Daten werden dabei nicht gelöscht, während der Operation ist aber
exklusiver Zugriff und vorübergehend zusätzlicher Speicher erforderlich.

Evidenz wird nicht automatisch gelöscht oder unbemerkt zusammengefasst. Für deutlich
größere Installationen ist später ein explizites Archiv vorgesehen, damit die
Herkunft weiterhin prüfbar bleibt. Details stehen in
[docs/architecture-0.4.md](docs/architecture-0.4.md).

## Mit Codex über MCP verwenden

Der lokale STDIO-Server liegt in `tools/neurofs_mcp.py` und benötigt nur Python 3.
Er bietet `neurofs_status`, `neurofs_relation_catalog`, `neurofs_resolve`,
`neurofs_alias_add`, `neurofs_hygiene_audit`, `neurofs_remember`,
`neurofs_remember_batch`, `neurofs_recall`, `neurofs_answer`, `neurofs_explain`
und `neurofs_optimize` an. Der Batch-Pfad nimmt
bis zu 500 Aussagen eines Informationsobjekts in einem MCP-Aufruf entgegen und
verwendet bereits aufgelöste Nodes erneut. Codex startet den Server bei Bedarf;
`start-mcp.ps1` muss nicht separat in einem sichtbaren Fenster laufen.

In der ChatGPT-Desktop-App unter **Settings → MCP servers → Add server** eintragen:

```text
Name:     neurofs
Typ:      STDIO
Command:  powershell
Args:     -NoProfile -ExecutionPolicy Bypass -File C:\ABSOLUTER\PFAD\NeuroFS\scripts\start-mcp.ps1
```

Alternativ als Codex-Konfiguration:

```toml
[mcp_servers.neurofs]
command = "powershell"
args = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "C:\\ABSOLUTER\\PFAD\\NeuroFS\\scripts\\start-mcp.ps1"]
default_tools_approval_mode = "writes"
```

Danach den lokalen Client neu starten. Die offizielle Codex-Dokumentation beschreibt
lokale STDIO-Server und die gemeinsame MCP-Konfiguration:
[developers.openai.com/codex/mcp](https://developers.openai.com/codex/mcp).

## 3D-Neuronenansicht

Die lokale Visualisierungs-App zeigt die in NeuroFS gespeicherten Knoten und
gerichteten Verbindungen als interaktiven 3D-Wissensraum. Sie liest dieselbe
`knowledge.db` wie der MCP-Server und verändert beim Anzeigen keine Daten.

```powershell
.\scripts\start-visualizer.ps1
```

Der Browser öffnet sich automatisch auf `http://127.0.0.1:8765`. Ziehen dreht den
Raum, das Mausrad zoomt und ein Klick auf ein Neuron zeigt seine stärksten
Beziehungen. Suche, Typfilter und Mindeststärke helfen bei größeren Graphen. Die
Ansicht lädt Änderungen aus dem Hauptchat automatisch alle 30 Sekunden nach.

Eine andere Datenbank oder ein anderer Port können explizit angegeben werden:

```powershell
.\scripts\start-visualizer.ps1 -Database 'D:\NeuroFS\wissen.db' -Port 9000
```

Die App benötigt außer Python 3 keine Web- oder npm-Pakete und bindet standardmäßig
nur an den lokalen Rechner.

Der MCP-Server speichert den optional übergebenen Rohtext nicht. Er verwendet ihn nur,
um lokal einen SHA-256-Hash zu berechnen. Der Analyzer formuliert daraus einzelne
gerichtete Aussagen. Die Server-Instruktion verbietet ausdrücklich, Ähnlichkeit,
gemeinsame Nachbarn oder Recall-Pfade als Identität zu behandeln.

## Evidenzbasiertes Lernen

Eine Quelle ist nicht auf Websites beschränkt. Sie kann ein Dokument, Gespräch,
Sensor, Dateisystemobjekt, eine Datenbank, API oder Website sein. Wiederholte
Information verstärkt Werte mit abnehmendem Zusatznutzen. Quellen mit demselben
`independence_key` gelten als möglicherweise abhängig, sodass Kopien weniger zählen
als unabhängige Bestätigungen.

`weight` beschreibt Assoziationsstärke, `confidence` die Unterstützung der konkreten
Behauptung und der Recall-Score die aktuelle Pfadaktivierung. Widerspruch senkt die
Confidence, bleibt aber vollständig mit Herkunft erhalten. Recall persistiert keine
indirekten Pfade als neue Fakten.

Die Konzeptauflösung und Datenhygiene stehen in
[docs/architecture-0.8.md](docs/architecture-0.8.md), der semantische Relationskatalog in
[docs/architecture-0.7.md](docs/architecture-0.7.md), die Antwortarchitektur in
[docs/architecture-0.6.md](docs/architecture-0.6.md), die Ingestion-Architektur in
[docs/architecture-0.5.md](docs/architecture-0.5.md) und die Identitätsinvarianten in
[docs/architecture-0.3.md](docs/architecture-0.3.md), das Betriebskonzept in
[docs/architecture-0.4.md](docs/architecture-0.4.md), das Schema in
[docs/database-schema.md](docs/database-schema.md) und die ausführbare SQL-Fassung in
[docs/schema.sql](docs/schema.sql).

SQLite ist gemeinfrei (Public Domain). Quelle der eingebundenen Amalgamation:
[sqlite.org/download.html](https://sqlite.org/download.html).
