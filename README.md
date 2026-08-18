# NeuroFS 0.9.2 Core

NeuroFS ist ein lokaler, KI-unabhängiger C++17-Graphspeicher mit SQLite-Backend.
Nodes besitzen eine stabile Identität; gerichtete Edges speichern typisierte
Relationen, Gewicht, Confidence und Zugriffsmetadaten. Quellenbelegte Unterstützung
und Widerspruch verändern die Werte, ohne jemals Node-Identitäten zu verschmelzen.

Version 0.9 ergänzt eine budgetierte assoziative Aktivierung. Sie bevorzugt starke
Pfade, kann nach Beziehungstyp und Richtung suchen und berücksichtigt Modalität,
Evidenzqualität sowie optional die Aktualität. Das neue MCP-Werkzeug
`neurofs_context` erzeugt daraus ein kleines, quellenbelegtes Kontextpaket für eine
KI. Ein indirekter Pfad bleibt dabei immer eine Assoziation und wird nie automatisch
als neuer Fakt gespeichert.

Version 0.9.2 macht diesen Abruf im 3D-Visualizer sichtbar. `recall`, `activate`,
`answer` und `context` erzeugen eine begrenzte Laufzeitspur außerhalb der
Wissensdatenbank. Der Modus `Letzte Anfrage` zeigt die zuletzt geprüften und
aktivierten Bahnen; `Live` verfolgt laufende Traversierungen oder spielt sehr kurze
Anfragen nachvollziehbar ab.

## Neu in 0.9.2

- Drei Visualizer-Modi: `Gesamtnetz`, `Letzte Anfrage` und `Live`.
- Der Core meldet geprüfte Kanten mit Reihenfolge, Richtung, Score, Tiefe und
  Bestpfadentscheidung bereits während `recall` und `activate`.
- Startknoten, akzeptierte Aktivierungen und nur untersuchte Alternativpfade werden
  mit verschiedenen Farben, Linien und Lichtimpulsen dargestellt.
- Kurze Anfragen werden im Live-Modus zeitversetzt wiedergegeben; längere Anfragen
  erscheinen während der tatsächlichen Traversierung.
- Laufzeitspuren liegen getrennt unter `NeuroFS/activity`, enthalten höchstens 5000
  Kantenereignisse pro Lauf und behalten nur zwei Ereignisdateien.
- Die Visualisierung erzeugt keine Nodes, Edges oder impliziten Identitäten.

Version 0.9.1 verbessert den 3D-Visualizer: Der Schalter über den Bereichen blendet
jetzt wahlweise alle Kategorien ein oder aus. Der räumliche Zoom reicht bis 25× und
bleibt beim Mausrad auf den Bereich unter dem Mauszeiger ausgerichtet.

## Neu in 0.9.1

- `Alle zeigen` wechselt zu `Alle ausblenden`, sobald sämtliche Bereiche aktiv sind.
- Nach `Alle ausblenden` kann gezielt nur eine einzelne Kategorie eingeschaltet werden.
- Eine absichtlich leere Auswahl bleibt bei der automatischen Aktualisierung erhalten.
- Echter räumlicher Zoom von 0,25× bis 25× statt des bisherigen Maximums von 3,5×.
- Mausrad-Zoom bleibt auf den Punkt unter dem Mauszeiger zentriert.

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

## Die wichtigsten Begriffe

| Begriff | Einfache Erklärung |
|---|---|
| Node | Ein eindeutig gespeicherter Begriff, beispielsweise `Feuer` oder `Wärme` |
| Edge | Eine gerichtete Beziehung zwischen zwei Nodes, beispielsweise `Feuer ERZEUGT Wärme` |
| Evidence | Ein Quellenbeleg, der eine Edge unterstützt oder ihr widerspricht |
| Recall | Der kompatible Abruf direkter und indirekter Nachbarn |
| Activation | Der 0.9-Abruf mit Budget, Relationsfokus und erklärbaren Scorefaktoren |
| Alias | Eine ausdrücklich zugeordnete Schreibweise für denselben Node |
| Merge | Eine bestätigte Zusammenführung zweier zuvor getrennter Node-Identitäten |

## Neu in 0.9

- Stärkste-Pfade-zuerst-Aktivierung mit festem `--budget`.
- Filter nach Relationsfamilie und Traversierungsrichtung.
- Schwächere Aktivierung möglicher Aussagen wie `KANN_VERURSACHEN`.
- Evidenzbewusste Scores: Quellenqualität und Widerspruch wirken über `confidence`.
- Optionale Aktualitätsgewichtung mit einer frei wählbaren Halbwertszeit.
- Vollständige Scorezerlegung pro Pfadschritt in der JSON-Ausgabe.
- Konservative Frageprofile, etwa kausal und eingehend für
  `Was verursacht Wärme?`.
- Kompakte, belegte KI-Kontextpakete über `neurofs_context`.
- Keine Persistierung indirekter Pfade und keine Identitätsableitung aus Nähe.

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

Am Ende sollte eine Ausgabe dieser Art erscheinen:

```text
All NeuroFS tests passed.
All NeuroFS MCP tests passed.
All NeuroFS answer tests passed.
NeuroFS core built: ...\build\Release\neurofs.exe
```

Der Befehl kompiliert NeuroFS und führt die automatischen Prüfungen aus. Er verändert
keine fachlichen Inhalte in der Wissensdatenbank.

Der Core ist kein dauerhaft laufender Server. Jeder Aufruf öffnet die Datenbank,
führt genau eine Operation aus und beendet sich wieder. Der einfachste Aufruf ist:

```powershell
.\scripts\neurofs.ps1 database stats
```

Beispielausgabe:

```text
nodes=708 edges=545 sources=7 items=29 evidence=557
database_bytes=417792 wal_bytes=0 reclaimable_bytes=0
```

`stats` liest nur. Die Zahlen zeigen gespeicherte Begriffe, Beziehungen, Quellen,
Informationsstände und Belege; auf einem neuen System sind sie entsprechend kleiner.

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

Beispielausgabe der ersten drei Befehle:

```text
node 1 [concept] Feuer
node 2 [concept] Wärme
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
```

`get-or-create` gibt einen vorhandenen Node zurück oder legt ihn einmalig an.
`link create` schreibt eine Beziehung; die IDs in der Ausgabe werden für weitere
Befehle verwendet. `recall` liest das Netz und aktualisiert nur die
Zugriffsmetadaten seiner ausgegebenen Pfade.

## Schnellstart unter Linux

Benötigt werden CMake, ein C++17-Compiler und Python 3. Die SQLite-Quelle ist im
Repository enthalten. Bauen und testen:

```bash
sh scripts/build.sh --tests
```

Core-Befehle verwenden unter Linux denselben Wrapper wie unter Windows:

```bash
sh scripts/neurofs.sh database stats
sh scripts/neurofs.sh node get-or-create concept Feuer
sh scripts/neurofs.sh recall 1 --depth 2 --limit 20 --min-score 0.05
```

Ohne `NEUROFS_DB` verwenden Core, MCP-Server und Visualizer gemeinsam
`${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/knowledge.db`. Der Laufzeitspeicher
für 0.9.2 liegt entsprechend im Unterverzeichnis `activity`. Eigene Pfade lassen
sich plattformübergreifend setzen:

```bash
export NEUROFS_DB=/srv/neurofs/knowledge.db
export NEUROFS_ACTIVITY_DIR=/srv/neurofs/activity
```

Weitere Linux-Starter sind `scripts/analyze.sh`, `scripts/ask.sh`,
`scripts/start-mcp.sh` und `scripts/start-visualizer.sh`. Nach einem Clone können
sie entweder mit `sh` aufgerufen oder einmalig mit `chmod +x scripts/*.sh`
ausführbar gemacht werden.

## Assoziationen mit 0.9 aktivieren

Der neue Befehl begrenzt die Suche auch in einem großen Netz:

```powershell
.\scripts\neurofs.ps1 activate 1 --depth 2 --budget 100 --limit 10
```

Beispielausgabe:

```text
activation root=1 evaluated=18/100 budget_exhausted=no
2  concept  Wärme  ->ERZEUGT  family=causal  modality=asserted  score=1.520  depth=1
```

`evaluated=18/100` bedeutet, dass 18 von höchstens 100 erlaubten
Kantenprüfungen benötigt wurden. Der Befehl erzeugt keine neuen Nodes, Edges oder
Fakten. Er aktualisiert nur `access_count` und `last_access` der ausgegebenen
Bestpfade.

Eine gezielte Ursachensuche sieht so aus:

```powershell
.\scripts\neurofs.ps1 activate 2 --family causal --direction in --depth 1
```

Damit werden nur kausale Kanten betrachtet, die zum Startknoten führen. Eine
Relation mit der Modalität `possible`, etwa `KANN_VERURSACHEN`, erhält den Faktor
`0.65` und wird nicht so behandelt, als wäre die Ursache sicher behauptet. Alle
Faktoren sind mit `--json` sichtbar. Die vollständige Erklärung steht in
[docs/architecture-0.9.md](docs/architecture-0.9.md).

## Konzepte sicher auflösen und bereinigen

Die 0.8-Auflösung findet kanonische Namen und explizit hinterlegte Varianten, ohne
aus Ähnlichkeit eine Identität abzuleiten:

```powershell
.\scripts\neurofs.ps1 node resolve "WÄRME" --type concept
.\scripts\neurofs.ps1 node alias add 3 "Wärmen" --kind inflection
.\scripts\neurofs.ps1 node alias add 3 "Hitzeenergie" --kind synonym
.\scripts\neurofs.ps1 node alias list 3
```

Beispielausgabe:

```text
node 3 [concept] Wärme via=normalized
alias 1 node=3 kind=inflection name=Wärmen
alias 2 node=3 kind=synonym name=Hitzeenergie
```

`resolve` liest nur. `alias add` schreibt dagegen eine ausdrücklich bestätigte
weitere Bezeichnung für denselben Node; es erzeugt keine Wissensbeziehung.

Mehrere Treffer bleiben mehrdeutig. In diesem Fall legt `get-or-create` keinen
neuen Node an und wählt auch keinen vorhandenen Kandidaten willkürlich aus.

Häufige Kodierungsfehler werden zunächst nur angezeigt:

```powershell
.\scripts\neurofs.ps1 node repair list
.\scripts\neurofs.ps1 node repair 424
.\scripts\neurofs.ps1 node repair 424 --commit
```

Beispielausgabe einer Vorschau:

```text
repair preview node=424 WÃ¤rme -> Wärme action=merge can_commit=yes
```

Wichtig: Die ersten beiden Befehle sind Vorschauen. Erst `--commit` verändert
Namen oder führt einen vorhandenen korrigierten Node zusammen. Vor größeren
Reparaturläufen sollte die Datei `%LOCALAPPDATA%\NeuroFS\knowledge.db` gesichert
werden.

Existiert der korrigierte Node schon, wird eine kontrollierte Zusammenführung
vorgeschlagen. Auch ein manueller Merge ist ohne `--commit` reine Vorschau:

```powershell
.\scripts\neurofs.ps1 node merge 424 3
.\scripts\neurofs.ps1 node merge 424 3 --commit
```

Beispielausgabe der Vorschau:

```text
merge preview source=424 target=3 edges=6 duplicates=1 can_commit=yes
```

Der zweite Befehl ist absichtlich weitreichend: Der Source-Node wird nach einer
erfolgreichen Zusammenführung gelöscht. Blockierte Vorschauen dürfen nicht durch
Automatisierung umgangen werden.

Details und Blockierregeln stehen in
[docs/architecture-0.8.md](docs/architecture-0.8.md).

## Text analysieren und übernehmen

Die Ingestion-Schicht verändert die Datenbank standardmäßig nicht. Der erste Aufruf
zeigt nur die erkannten Aussagen:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme."
```

Beispielausgabe:

```text
NeuroFS-Ingestion preview: 2 Aussagen Vorschau
  0001: preview (2 Aussagen)
    Feuer --ERZEUGT--> Wärme
    Heizung --FUEHRT_ZU--> Wärme
```

Hier wurde noch nichts gelernt. Die Vorschau zeigt, welche gerichteten Aussagen
der einfache Analyzer tatsächlich erkannt hat.

Erst `--commit` übernimmt die geprüften Aussagen als quellenbelegte Evidenz:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme." `
  --source-locator "notiz:feuer-1" --commit

.\scripts\analyze.ps1 file .\wissen.txt --commit
```

Beispielausgabe eines erfolgreichen Schreibvorgangs:

```text
NeuroFS-Ingestion completed: 1 Aussagen gespeichert
  0001: committed (1 Aussagen)
```

`--commit` legt Nodes, Edges, Quelle, Informationsobjekt und Evidenz an oder
verwendet identische vorhandene Datensätze erneut. Der Rohtext selbst wird nicht in
der Wissensdatenbank gespeichert.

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

Beispielausgabe des zweiten Befehls:

```text
KANN_VERURSACHEN family=causal base=VERURSACHT modality=possible polarity=positive direction=directed inverse=KANN_VERURSACHT_WERDEN_DURCH transitive=no
```

`relation describe` liest nur. Die Ausgabe zeigt, dass die grammatische Form
normalisiert wurde und die Aussage ausdrücklich nur eine Möglichkeit beschreibt.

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

Gekürzte Beispielausgabe:

```text
NeuroFS kennt zu „Feuer“ 4 direkte gespeicherte Beziehungen und 6 indirekte Assoziationen.
Direkte Aussagen:
- Feuer erzeugt Wärme. (Score 1.520)
Indirekte Assoziationen; sie sind keine Identitätsaussagen:
- Heizung: Feuer --ERZEUGT→ Wärme ←ERZEUGT-- Heizung (Score 0.804)
```

Die Zahlen hängen von den gespeicherten Quellen und Widersprüchen ab. Eine
indirekte Assoziation erklärt nur einen gefundenen Pfad; sie behauptet insbesondere
nicht, dass `Heizung` und `Feuer` dasselbe sind.

0.9 kann eindeutige Fragerichtungen automatisch fokussieren:

```powershell
.\scripts\ask.ps1 "Was verursacht Wärme?" --depth 1
```

Die Frage wählt die kausale Relationsfamilie und eingehende Kanten. Mit `--family`
und `--direction` lässt sich dieses Profil ausdrücklich überschreiben.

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
neurofs --db knowledge.db activate 1 --depth 3 --budget 256 --limit 20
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

Beispielausgabe von `optimize`:

```text
database optimized: database_bytes=417792 reclaimable_bytes=0
```

Die erste Optimize-Variante aktualisiert interne SQLite-Statistiken. `--vacuum`
schreibt die Datenbankdatei neu und benötigt exklusiven Zugriff; deshalb sollte vor
diesem Befehl eine Sicherung vorhanden sein.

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
`neurofs_remember_batch`, `neurofs_recall`, `neurofs_activate`,
`neurofs_answer`, `neurofs_context`, `neurofs_explain` und `neurofs_optimize` an.
`neurofs_activate` liefert die vollständige Scorezerlegung;
`neurofs_context` reduziert sie auf ein kompaktes, quellenbelegtes Paket für eine
KI. Der Batch-Pfad nimmt
bis zu 500 Aussagen eines Informationsobjekts in einem MCP-Aufruf entgegen und
verwendet bereits aufgelöste Nodes erneut. Codex startet den Server bei Bedarf;
`start-mcp.ps1` beziehungsweise `start-mcp.sh` muss nicht separat in einem
sichtbaren Fenster laufen.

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

Unter Linux lautet die entsprechende Konfiguration:

```toml
[mcp_servers.neurofs]
command = "/bin/sh"
args = ["/ABSOLUTER/PFAD/NeuroFS/scripts/start-mcp.sh"]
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

Unter Linux:

```bash
sh scripts/start-visualizer.sh
```

Beispielausgabe:

```text
NeuroFS 3D läuft auf http://127.0.0.1:8765/
Datenbank: C:\Users\NAME\AppData\Local\NeuroFS\knowledge.db
Aktivität: C:\Users\NAME\AppData\Local\NeuroFS\activity
Beenden mit Strg+C
```

Der Starter liest die Datenbank nur und öffnet die Ansicht im Browser. Über den
Schalter `Alle ausblenden` werden zunächst sämtliche Bereiche deaktiviert. Danach
kann beispielsweise nur `concept` eingeschaltet werden, ohne alle übrigen
Kategorien einzeln abwählen zu müssen.

Der Browser öffnet sich automatisch auf `http://127.0.0.1:8765`. Ziehen dreht den
Raum, das Mausrad zoomt und ein Klick auf ein Neuron zeigt seine stärksten
Beziehungen. Suche, Typfilter und Mindeststärke helfen bei größeren Graphen. Die
Ansicht lädt Änderungen aus dem Hauptchat automatisch alle 30 Sekunden nach.

Über der 3D-Ansicht stehen drei Modi zur Verfügung:

- `Gesamtnetz` zeigt wie bisher alle über Typ und Mindeststärke gewählten Daten.
- `Letzte Anfrage` isoliert die Bahnen des letzten `recall`, `activate`, `answer`
  oder `context`-Aufrufs. Cyan markiert übernommene Aktivierungen, violett gestrichelte
  Linien zeigen untersuchte Alternativen und Orange kennzeichnet den Startknoten.
- `Live` liest die Laufzeitspur alle 400 Millisekunden. Bei einer längeren Anfrage
  erscheinen Kanten während der Traversierung. Bereits abgeschlossene kurze Anfragen
  werden automatisch Schritt für Schritt wiedergegeben.

Die Spur liegt nicht in `knowledge.db`. Unter Windows verwendet NeuroFS
`%LOCALAPPDATA%\NeuroFS\activity`, unter Linux standardmäßig
`${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/activity`. Es bleiben nur
`current.json`, `latest.json` sowie
höchstens zwei begrenzte JSONL-Ereignisdateien. Damit wächst die Wissensdatenbank
durch den Visualizer nicht. Der Visualizer selbst verändert auch keine
Zugriffsmetadaten; die normalen Regeln des ausgeführten Recall- oder
Aktivierungsaufrufs bleiben davon unberührt.

Der Zoom reicht seit 0.9.1 bis 25×. Beim Scrollen bleibt der Punkt unter dem
Mauszeiger im Fokus, sodass sich auch eng beieinanderliegende Neuronen genauer
untersuchen lassen. `⌾` oder der Reset-Button stellen die Ausgangsansicht wieder her.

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

Die assoziative Aktivierung steht in
[docs/architecture-0.9.md](docs/architecture-0.9.md), die Konzeptauflösung und
Datenhygiene in [docs/architecture-0.8.md](docs/architecture-0.8.md), der semantische Relationskatalog in
[docs/architecture-0.7.md](docs/architecture-0.7.md), die Antwortarchitektur in
[docs/architecture-0.6.md](docs/architecture-0.6.md), die Ingestion-Architektur in
[docs/architecture-0.5.md](docs/architecture-0.5.md) und die Identitätsinvarianten in
[docs/architecture-0.3.md](docs/architecture-0.3.md), das Betriebskonzept in
[docs/architecture-0.4.md](docs/architecture-0.4.md), das Schema in
[docs/database-schema.md](docs/database-schema.md) und die ausführbare SQL-Fassung in
[docs/schema.sql](docs/schema.sql).

SQLite ist gemeinfrei (Public Domain). Quelle der eingebundenen Amalgamation:
[sqlite.org/download.html](https://sqlite.org/download.html).
