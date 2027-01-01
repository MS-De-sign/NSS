# NSS(1) · Befehlsreferenz für 1.4.29

[English](manual.en.md) · [Schritt für Schritt](getting-started.md) · [Längere Beispielausgaben](cli-1.0.md) · [Übersicht](README.md)

[Aufruf](#start) · [Knoten](#node) · [Relationen](#relation) · [Belege](#source) · [Lernen](#learn) · [Abruf](#query) · [Datenbank](#db) · [Analyse](#input) · [Prüfliste](#review) · [3D](#ui) · [MCP](#mcp) · [Werkzeuge](#tools) · [Pfade und Fehler](#env)

<a id="start"></a>

## Name und Aufruf

NSS verbindet typisierte Begriffe in einer lokalen SQLite-Datenbank. Der Core ruft Beziehungen ab, der Analyzer erzeugt Lernvorschläge und `ask` formuliert Antworten aus dem Graphen.

~~~text
nss [--language german|english] [--db PATH] [--json] COMMAND
nss -h | --help
analyze (text TEXT | file PATH | review [ACTION]) [OPTIONS] [--language german|english]
ask QUESTION [OPTIONS] [--language german|english]
~~~

`nss`, `analyze` und `ask` stehen hier für die folgenden Starter. Ersetze in jedem Beispiel das erste Wort. Benutze genau eine Plattform.

| | PowerShell | Linux |
|---|---|---|
| `nss` | `.\scripts\nss.ps1` | `sh scripts/nss.sh` |
| `analyze` | `.\scripts\analyze.ps1` | `sh scripts/analyze.sh` |
| `ask` | `.\scripts\ask.ps1` | `sh scripts/ask.sh` |

~~~powershell
.\scripts\nss.ps1 --json database version
~~~

~~~sh
sh scripts/nss.sh --json database version
~~~

- Die Starter wählen die Datenbank über `NSS_DB`. Das direkte Programm akzeptiert `--db PFAD` vor dem Befehl, sonst öffnet es `nss.db` im Arbeitsverzeichnis. Auch eine Statusabfrage kann eine Datei initialisieren oder ein altes Schema migrieren. `--help` zeigt die Version und Syntax ohne die Datenbank zu öffnen.
- `--json` vor dem Core-Befehl liefert strukturierte Daten. Bei `ask` und `analyze` steht es nach dem Befehl. `analyze review --help` zeigt auch die Entscheidungsoptionen.
- Großgeschriebene Platzhalter durch eigene Werte ersetzen. Eckige Klammern kennzeichnen optionale Teile. IDs sind lokale positive Zahlen. `JOB` bezeichnet die Zeichenfolge vor `.review.json`, `ENTRY` die Kandidatenkennung aus `review show`. Beispiele sind unabhängig und setzen passende IDs voraus.
- **Schreibwirkung** · Nur dort, wo „Vorschau“ steht, wartet ein Befehl auf `--commit`. Anlegen, Beobachten, Zuordnen und Wartung können sofort schreiben. Nutze für Übungen eine separate Datenbank.

<a id="language"></a>

### Ausgabesprache wählen

Gib `--language german` oder `--language english` einmal pro Aufruf an. Die Option kann vor dem Befehl oder am Ende stehen. Sie gilt für den laufenden Prozess. Beim nächsten Aufruf kannst du die Sprache wechseln, auch innerhalb derselben Prüfliste. Ohne die Option bleiben die bisherigen Vorgaben erhalten. So gibt der Core seine Meldungen auf Englisch aus, während Antworten, Prüfmenü und Simulator auf Deutsch erscheinen.

~~~powershell
.\scripts\nss.ps1 database stats --language german
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme." --language english
.\scripts\ask.ps1 "Was ist Feuer?" --language german
.\scripts\start-visualizer.ps1 --language english
~~~

~~~sh
sh scripts/nss.sh database stats --language german
sh scripts/analyze.sh text "Feuer erzeugt Wärme." --language english
sh scripts/ask.sh "Was ist Feuer?" --language german
sh scripts/start-visualizer.sh --language english
~~~

| Gleicher Vorgang | `--language german` | `--language english` |
|---|---|---|
| Vorschau des Satzes oben | `NSS · Vorschau: 1 Aussage` | `NSS · Preview: 1 claim` |
| Gelernte Beziehung abrufen | `Feuer erzeugt Wärme.` | `Feuer produces Wärme.` |
| Offene Prüfliste bedienen | `Auswahl` | `Choice` |
| Anfrage erneut anzeigen | **Letzte Anfrage** | **Last query** |

Die Vorschau lässt die Datenbank unverändert. Lade für die Beispielantwort zuerst das [Beispielnetz](getting-started.md#b). Beide Sprachen verwenden dieselben Knoten, Bewertungen und Belege. Auch Fragen wie `What is Feuer?`, `What does Feuer produce?` und `What causes Wärme?` sind möglich. Suche nach dem gespeicherten Begriff oder einem hinterlegten Alias. NSS setzt `Fire` und `Feuer` nicht automatisch gleich.

Die Option gilt auch für `--help`, `review`, `start-mcp`, `build`, `package` und die Python-Messwerkzeuge. Öffne beim englischen Simulator die ausgegebene Adresse mit `?language=english`. Die Sprache gilt pro Browser-Tab.

- Begriffe, Quellenausschnitte, eigene Beschreibungen, Relationsschlüssel und Befehlswerte wie `--action accept` bleiben erhalten. Meldungen des Betriebssystems, externer Werkzeuge oder eines Modells können in der Originalsprache erscheinen.
- JSON-Feldnamen, Protokollkennungen und Entscheidungscodes bleiben stabil. Lesbare Texte wie `answer_text` können sich ändern. Nutze für Automatisierungen die strukturierten Felder.
- Die Option steuert die Anzeige. Der einfache Analyzer verwendet weiter deutsche Satzmuster. Ollama erhält denselben Quelltext und dieselben Anweisungen. Prüfregeln und Schwellenwerte bleiben gleich.

<a id="node"></a>

## Begriffe und Aliase

### `node create TYPE NAME`

Legt einen Knoten an. Ein belegter Schlüssel führt zum Fehler.

**Beispiel** · `nss node create concept Feuer` → `node 1 [concept] Feuer`

### `node get-or-create TYPE NAME`

Sucht im selben Typ, entfernt äußere Leerzeichen und vergleicht den normalisierten Namen ohne Beachtung der Großschreibung. Die erste gespeicherte Schreibweise bleibt sichtbar.

**Beispiel** · `nss node get-or-create concept "  FEUER  "` → `node 1 [concept] Feuer`

### `node find TYPE NAME`

Sucht einen kanonischen Namen innerhalb eines Typs. Legt nichts an.

**Beispiel** · `nss node find concept feuer` → Treffer für Knoten 1.

### `node resolve NAME [--type TYPE]`

Sucht Namen und Aliase, auch über mehrere Typen. Bei mehreren Treffern erst den gemeinten Begriff klären.

**Beispiel** · `nss node resolve Feuer --type concept` → `node 1 [concept] Feuer via=canonical`

### `node alias add NODE ALIAS [--kind KIND]`

Trägt eine alternative Bezeichnung ein. Standard ist `synonym`. Verwende nur echte Alternativnamen desselben Begriffs.

**Beispiel** · `nss node alias add 24 H2O --kind formula` → Wasser ist auch als H2O auffindbar, falls 24 Wasser ist.

### `node alias list NODE`

Listet Alias-ID, Art und Schreibweise.

**Beispiel** · `nss node alias list 24` → `1  formula  H2O`

### `node duplicate list`

Meldet mögliche Mehrfacheinträge. Gleiche Schreibweisen können verschiedene Bedeutungen haben.

**Beispiel** · `nss node duplicate list` → Kandidatenpaare zur Prüfung.

### `node merge SOURCE TARGET [--allow-cross-type] [--commit]`

Vorschau einer Zusammenführung. Nach Freigabe bleibt TARGET erhalten, SOURCE entfällt. Verschiedene Typen erfordern identische normalisierte Hauptnamen und die ausdrückliche Option. Bei Konflikten `can_commit` beachten.

**Beispiel** · `nss node merge 33 24 --allow-cross-type` → Zeigt betroffene Kanten und mögliche Duplikate.

### `node repair list`

Sucht typische Zeichenkodierungsfehler in gespeicherten Namen. Prüfe zuvor die Darstellung des Terminals.

**Beispiel** · `nss node repair list` → Liste möglicher Reparaturen.

### `node repair NODE [--commit]`

Zeigt die geplante Änderung und prüft auf Kollisionen. Mit Freigabe wird der Name geändert.

**Beispiel** · `nss node repair 8` → Vorschau auf die berichtigte Schreibweise.

<a id="relation"></a>

## Relationen und direkte Kanten

### `relation list`

Listet den Katalog einschließlich eigener Definitionen.

**Beispiel** · `nss relation list` → Namen und Bedeutungen, z. B. `ERZEUGT`.

### `relation describe NAME`

Löst auch bekannte grammatische Varianten auf.

**Beispiel** · `nss relation describe ERZEUGT` → `ERZEUGT family=causal base=ERZEUGT modality=asserted polarity=positive direction=directed …`

### `relation add NAME --family FAMILY --base BASE --description TEXT [OPTIONS] --commit`

Erweitert den Katalog dauerhaft. Ohne `--commit` wird der Aufruf abgewiesen. Die Beschreibung braucht mindestens zwei Wörter und zwölf Zeichen.

**Beispiel** · `nss relation add MISST_NICHT --family custom --base MISST --description "Verneint eine Messung" --polarity negative --commit` → Neue negative Relation zur positiven Basis `MISST`.

| Option | Bedeutung und Entscheidung |
|---|---|
| `--family`, `--base` | Familie für Filter, z. B. `causal` oder `custom`, und Kernbedeutung. „custom“ sagt nichts über positiv oder negativ aus. |
| `--modality` | `asserted` (behauptet, Standard), `possible` (möglich), `probable` (wahrscheinlich), `necessary` (notwendig), `recommended` (empfohlen), `prohibited` (verboten), `permitted` (erlaubt). |
| `--polarity` | `positive` bejaht die Relation, `negative` verneint eine bereits vorhandene positive Basis. „Verringert“ bejaht eine Verringerung und ist deshalb positiv. |
| `--direction` | `directed` (Standard) hat eine feste Richtung. Bei `symmetric` gilt dieselbe Bedeutung auch rückwärts, etwa bei Ähnlichkeit. |
| `--inverse NAME`, `--transitive` | Benennen die Umkehrrelation und markieren Transitivität. Diese Angaben erzeugen keine zusätzlichen belegten Aussagen. |

### `link create FROM TO REL [--weight N] [--confidence N]`

Schreibt eine gerichtete Kante mit manuellen Startwerten. Gewicht muss endlich sein, Confidence liegt zwischen 0 und 1. Beide Vorgaben sind 1. Für nachvollziehbare Belege nutze `evidence observe`.

**Beispiel** · `nss link create 1 2 ERZEUGT --weight 0.8 --confidence 1` → `created edge 1: 1 -[ERZEUGT]-> 2 weight=0.8 confidence=1`

<a id="source"></a>

## Quellen, Inhalte und Belege

Eine Quelle kann mehrere Abschnitte haben. Jeder Abschnitt kann mehrere Aussagen stützen oder ihnen widersprechen. `SOURCE`, `ITEM`, `NODE` und `EDGE` haben getrennte Nummernkreise.

### `source get-or-create KIND LOCATOR [--name NAME] [--independence-key KEY] [--reliability N]`

Legt die Quelle an oder verwendet sie wieder. Gib Kopien desselben Ursprungs denselben Schlüssel. Zuverlässigkeit 0 bis 1, hier standardmäßig 1.

**Beispiel** · `nss source get-or-create document demo:notes --name Notizen --independence-key notes --reliability 0.85` → `source 1 document demo:notes reliability=0.85 independence_key=notes`

### `item get-or-create SOURCE REF HASH`

Verknüpft einen stabilen Abschnitt und seinen Inhaltshash mit der Quelle. Der Beispielhash ist gekürzt. Verwende für echte Inhalte den vollständigen Hash.

**Beispiel** · `nss item get-or-create 1 p1 sha256:abc` → `item 1 source=1 ref=p1 hash=sha256:abc`

### `evidence observe ITEM FROM TO REL support|contradict [--confidence N]`

Schreibt eine Beobachtung und berechnet die Kante neu. Die Extraktionssicherheit (0 bis 1, Standard 1) bewertet die Wiedergabe des Textes. `contradict` widerspricht der angegebenen Aussage.

**Beispiel** · `nss evidence observe 1 1 2 ERZEUGT support --confidence 0.9` → `evidence 1 edge=1 stance=support … support=1 contradict=0`

### `evidence list EDGE`

Zeigt Beobachtungen zu einer Kante.

**Beispiel** · `nss evidence list 1` → `1  item=1  stance=support  confidence=0.9`

### `evidence explain EDGE`

Ergänzt Herkunft und Abschnitt zum Nachprüfen.

**Beispiel** · `nss evidence explain 1` → `1  stance=support  confidence=0.9  source=document:demo:notes  ref=p1`

### `source reliability SOURCE VALUE`

Ändert die Quellenzuverlässigkeit und bewertet betroffene Kanten neu. 0 bedeutet kein Beitrag, 1 maximaler Beitrag. Zwischenwerte sind eine begründete Einschätzung.

**Beispiel** · `nss source reliability 1 0.7` → `source 1 reliability=0.7`

**Was bewirkt ein Widerspruch?** Ein Gegenbeleg kann die Verbindung als Thema stärken und zugleich die Sicherheit der konkreten Aussage senken. Für jede Ursprungsgruppe wird die Summe der Produkte aus Zuverlässigkeit und Extraktionssicherheit je Seite über `1 − exp(−Summe)` begrenzt. Zehn Kopien sind deshalb keine zehn unabhängigen Quellen. Ein Abruf allein liefert keinen weiteren Beleg. [Rechenmodell](architecture-0.3.md)

<a id="learn"></a>

## Lernplan und Rücknahme

### `learn batch FILE [--commit]`

Prüft einen JSON-Lernplan und zeigt die voraussichtlichen Änderungen. Erst die Freigabe schreibt alles atomar. Eine bereits bekannte Beobachtung zählt nicht erneut als unabhängig.

**Beispiel** · `nss learn batch docs/examples/network.json` → `claims=73 new_nodes=57 new_edges=73 new_evidence=73 …`

Maximal 8 MiB und 1 bis 500 Aussagen pro Plan. [Beispieldatei](examples/network.json) mit `protocol`, `source`, `item` und `claims`. Für strukturierte Einschränkungen wie Anzahl, Bedingung, Grad oder Häufigkeit braucht es `nss-learn/2`. Ältere Pläne ohne solche Felder dürfen `neurofs-learn/1` verwenden. Ein indirekter Pfad ist kein Grund, `IST` einzutragen. [Feldbeschreibung](qualified-claims.md)

### `learn rollback ITEM --source-id ID --expected-evidence N --expected-new-edges N --expected-new-nodes N [--remove-source] [--remove-relation NAME]... [--commit]`

Prüft die Rücknahme gegen die gespeicherten Zähler. Nur ausdrücklich gewählte und sicher entfernbare Quellen oder Relationen mit entfernen. Vor dem Anwenden sichern. Bei Prüflisten vorzugsweise `review rollback` verwenden.

**Beispiel** · `nss learn rollback 1 --source-id 1 --expected-evidence 2 --expected-new-edges 2 --expected-new-nodes 3` → Vorschau oder Abbruch bei unpassenden Zählern.

<a id="query"></a>

## Abrufen und Fragen stellen

### `recall NODE [--depth N] [--limit N] [--min-score N] [--trace PATH]`

Durchsucht beide Richtungen, vermeidet Zyklen und gibt pro Ziel nur den besten Pfad zurück. Sortiert absteigend. Standard ist Tiefe 1 ohne Ergebnisgrenze, Mindestwert 0.

**Beispiel** · `nss recall 1 --depth 2` → `Wärme … score=0.8 depth=1`, `Heizung … score=0.476 depth=2`

Für `d` Kanten gilt `score = Produkt(weight × confidence) × 0.85^(d−1)`. Beispiel mit zwei Kanten und voller Sicherheit ergibt `0.8 × 0.7 × 0.85 = 0.476`. Der Pfeil zeigt die Richtung der gespeicherten Kante. `<-LIEFERT` bedeutet, dass der angezeigte Nachbar etwas liefert. Jeder an mindestens einem ausgegebenen besten Pfad beteiligten Kante wird pro Abruf genau ein Zugriff zugerechnet. `access_count` und `last_access` ändern sich auch bei einem nur zur Abfrage gedachten Aufruf. Verworfene Pfade allein zählen nicht.

### `activate NODE [RETRIEVAL OPTIONS] [--budget N] [--family FAMILY] [--direction both|out|in] [--recency-half-life-days N]`

Bevorzugt starke Pfade, berücksichtigt die Modalität und optional das Alter. Das Budget begrenzt die Arbeit und kann Treffer ausschließen. Standardwerte für Tiefe, Limit, Mindestwert, Budget und Richtung sind 2, 20, 0.05, 256 und `both`.

**Beispiel** · `nss activate 1 --direction out --family causal --budget 256` → `activation root=1 evaluated=1/256 budget_exhausted=no`

- Die vier Optionen von `recall` gelten auch für `activate`. Tiefe und Budget sind mindestens 1. `--limit` begrenzt die Ausgabe, `--min-score` ist nicht negativ. `--trace build/query.jsonl` schreibt eine Aktivitätsspur. Diese kann Namen und Suchwege enthalten.
- `--family` filtert nach Katalogfamilie. `out` folgt ausgehenden, `in` eingehenden Kanten. Symmetrische Relationen können in beiden Richtungen gelten.
- `--recency-half-life-days 30` halbiert den Altersfaktor pro 30 Tage seit der jüngsten Beobachtung, ersatzweise seit Erstellung der Kante. 0 deaktiviert den Faktor. Das verändert die Rangfolge beim Abruf.

### `ask QUESTION [--node-type TYPE] [--depth N] [--limit N] [--min-score N] [--budget N] [--family FAMILY] [--direction both|out|in] [--recency-half-life-days N] [--json]`

Akzeptiert einen Begriff oder unterstützte deutsche oder englische Frageformen. Trennt direkte Aussagen von indirekten Assoziationen. Standard wie Aktivierung, aber höchstens 12 Treffer. Die Frage kann Richtung und Familie eingrenzen. Der Knotentyp klärt Mehrdeutigkeiten.

**Beispiel** · `ask "Was erzeugt Feuer?"` → `Feuer erzeugt Wärme. … Feuer erzeugt Licht. …`

<a id="db"></a>

## Datenbank und Wartung

### `database stats`

Zeigt Anzahl der Datensätze sowie Platzbedarf und freien Platz innerhalb der Datei.

**Beispiel** · `nss database stats` → `schema=2 nodes=3 edges=2 sources=1 items=1 evidence=2`

### `database version`

Vergleicht Schema und unterstützte Version. Die Programmversion steht in `--help`.

**Beispiel** · `nss --json database version` → `{"schema_version":2,"supported_schema_version":2}`

### `database check [--full]`

Schnelle oder vollständige Integritätsprüfung einschließlich Fremdschlüsseln. Prüft die Datenstruktur, keine inhaltlichen Wahrheiten.

**Beispiel** · `nss database check --full` → `database check passed: mode=full schema=2 foreign_key_violations=0`

### `database backup PATH`

Erstellt eine konsistente Kopie an einem neuen Ziel. Prüflisten und Texte separat sichern.

**Beispiel** · `nss database backup build/before.db` → `database backup created: build/before.db …`

### `database restore PATH [--commit]`

Prüft die angegebene Sicherung in der Vorschau. Die Freigabe ersetzt die aktive Datenbank und legt zuvor eine Sicherheitskopie an. Andere Schreibzugriffe vorher beenden.

**Beispiel** · `nss database restore build/before.db` → `restore preview: … can_commit=yes`

### `database optimize [--vacuum]`

Startet SQLite-Wartung. `--vacuum` baut die Datei kompakt neu auf. Plane freien Platz und eine Schreibpause ein.

**Beispiel** · `nss database optimize --vacuum` → `database optimized and compacted: …`

<a id="input"></a>

## Textanalyse und Ollama

### `analyze text TEXT [OPTIONS]`

Analysiert den angegebenen Text. Ohne Schreiboption erscheint eine Vorschau. Die einfachen deutschen Regeln erkennen nur bestimmte Satzmuster.

**Beispiel** · `analyze text "Feuer erzeugt Wärme."` → `NSS-Ingestion preview: 1 Aussage Vorschau` · `Feuer --ERZEUGT--> Wärme`

### `analyze file PATH [OPTIONS]`

Liest eine lokale `.txt`-Datei. UTF-8 mit oder ohne BOM wird unterstützt, ebenso Windows-1252 als Rückfall. Eine URL lädt keine Webseite.

**Beispiel** · `analyze file docs/examples/learn.txt --analyzer ollama --auto-review --review` → Prüfliste mit Entscheidungen und Job-ID. Keine gelernten Kanten.

| Option für `file` und `text` | Wirkung |
|---|---|
| `--source-kind KIND`, `--source-locator ID`, `--source-name NAME` | Standard für Dateien ist `file` mit absolutem Pfad und Dateinamen. Inline gilt `text` mit `manual:…` aus dem Inhaltshash. Für die spätere Dateiprüfung den ursprünglichen Pfad als Locator belassen. |
| `--independence-key KEY` | Kopien derselben Quelle zusammenfassen. Ohne Angabe aus Art und Locator abgeleitet. |
| `--source-reliability N` | 0 bis 1. Für Ollama beim Schreiben ausdrücklich angeben, falls nicht im Auftrag hinterlegt. Bei einfachem Direktimport standardmäßig 1. |
| `--chunk-size N` | Zielgröße in Zeichen, Standard 2400, Minimum 200. Beispiel `1600`. Kleinere Abschnitte können den Zusammenhang eines Satzes schwächen. |
| `--analyzer simple / command / ollama` | Standard `simple` für feste Satzmuster. `command` ruft ein eigenes Programm auf, `ollama` ein Modell. |
| `--analyzer-command PATH`, `--analyzer-arg ARG` | Für `command` die ausführbare Datei und je Argument eine Option. Liest `neurofs-analyzer/1` als UTF-8-JSON von stdin. Erwartet auf stdout eine JSON-Liste oder `{"claims": [...]}`. |
| `--ollama-url URL` | Standard `http://127.0.0.1:11434`. NSS ergänzt `/api/chat`. Eine fremde Adresse überträgt die Textdaten an diesen Dienst. |
| `--ollama-model MODEL`, `--ollama-timeout N` | `qwen3.5:9b` und 180 Sekunden pro Anfrage. Bei langen Läufen z. B. `--ollama-timeout 900`. |
| `--auto-review`, `--ollama-review-model MODEL` | Zweitprüfung mit Ollama und `--review`. Standard ist das Extraktionsmodell. Eine zweite Prüfung kann dieselben Fehler machen. |
| `--auto-review-threshold N` | 0.5 bis 1, Standard 0.98. Die technische Prüfung bleibt aktiv. Bei vollständig belegten Aussagen kann im Audit unter weiteren Bedingungen ein positives Urteil ab 0.95 reichen. Eine strengere Schwelle über 0.98 schaltet diesen Weg aus. |
| `--no-memory-context` | Schaltet den Abgleich mit vorhandenem Wissen für die Zweitprüfung aus. |
| `--review` | Speichert die Prüfliste lokal. Eine Bestätigung hier ist noch keine Übernahme ins Wissensnetz. |
| `--commit` | Alternative zu `--review`. Kann freigegebene einfache oder externe Analysen abschnittsweise schreiben. Ollama mit Vorschlägen durchläuft weiterhin die Abschlussprüfung über einen Prüfauftrag. |
| `--force` | Startet einen neuen Lauf. Mit `--review` und vorhandener Prüfliste entsteht ein separater Versuch. Ohne `--force` kann ein Ergebnis wiederverwendet werden. |
| `--json` | Strukturierter Bericht für Programme. Entscheidungsstatus und Zähler prüfen. |

<a id="review"></a>

## Prüfaufträge

Alle folgenden Einträge beginnen mit `analyze review`. Die normale Reihenfolge ist `list → show → interactive → audit → show → commit`. Die Datei zu `JOB` liegt im Prüfverzeichnis. `--json` ist für die nicht interaktiven Ausgaben gedacht. Die Filterwerte für `--category` sind `claim` (vorvalidiert), `relation_proposal` (neue Relation) und `rejected_claim` (technisch gesperrt).

### `review list [--all]`

Listet offene Aufträge, mit `--all` auch abgeschlossene.

**Beispiel** · `analyze review list --all` → `… completed offen=0 …`

### `review show JOB [--category CATEGORY]`

Zeigt Kandidaten und Entscheidungen. `--json` liefert auch die Quelle, Belege und den Prüfstatus.

**Beispiel** · `analyze review show JOB --json` → `review.pending_count`, `review.quality_audit_status`, `review.quality_audit_current`, `items`

### `review [interactive] [JOB] [--category CATEGORY]`

Öffnet das Auswahlmenü. Ohne Job-ID wählst du einen Auftrag. `review JOB` ist die Kurzform. Lies zuerst den Quellsatz.

**Beispiel** · `analyze review interactive JOB --category relation_proposal` → Zeigt Vorschläge für neue Relationstypen.

### `review groups JOB`

Fasst offene Vorschläge nach Relationsnamen zusammen.

**Beispiel** · `analyze review groups JOB` → Eine Gruppe pro vorgeschlagenem Namen oder `Keine offenen Relationsgruppen.`

### `review recheck JOB [--pending-only] [OPTIONS]`

Prüft die vorhandenen Kandidaten ohne erneute Extraktion. Eine vollständige Wiederholung ist nur vor der ersten manuellen Entscheidung möglich. Danach erhält `--pending-only` die getroffenen Entscheidungen. Verwende für die weiteren Schritte die ausgegebene Job-ID. Sie kann neu sein oder zu einer vorhandenen Prüfliste gehören.

**Beispiel** · `analyze review recheck JOB --pending-only --ollama-timeout 900` → `Erneute Extraktionen: 0`

### `review audit JOB [OPTIONS]`

Prüft nach den Entscheidungen die angenommenen Aussagen gegen den Originaltext. Kann Aussagen erneut öffnen oder Lücken finden. Prüfe danach erneut den Status. Ein erfolgreicher Programmlauf kann offene Punkte enthalten.

**Beispiel** · `analyze review audit JOB --ollama-model qwen3.5:9b --ollama-timeout 900` → `Abschlussprüfung … 2 unauffällig, 0 wieder geöffnet`

`audit` und `recheck` akzeptieren `--ollama-url`, `--ollama-model`, `--ollama-timeout` und `--auto-review-threshold`. `recheck` unterstützt zusätzlich `--no-memory-context`. Für einen neuen Extraktionsversuch nutze den ursprünglichen Dateibefehl mit `--review --force`.

### `review decide JOB ENTRY --action ACTION [FIELDS]`

Speichert eine Entscheidung in einer aktiven Prüfliste und macht ein früheres Audit ungültig. Ersetze ENTRY durch die Kennung aus `show`.

**Beispiel** · `analyze review decide JOB ENTRY --action map --relation ERZEUGT` → Ordnet dem Kandidaten die geprüfte Katalogrelation zu.

| `--action` und Beispiel für die weiteren Argumente | Wirkung |
|---|---|
| `accept` | Unverändert annehmen, nur für `claim`. |
| `map --relation ERZEUGT` | Einen bedeutungsgleichen Vorschlag zuordnen. Eine Möglichkeit wie `KANN_ERZEUGEN` bleibt eine Möglichkeit. |
| `edit --object-name Wärme --object-type concept` | Einzelne Felder ersetzen und erneut validieren. Auch `--subject-name`, `--subject-type`, `--relation`, `--stance support` oder `contradict`, `--confidence 0.9` und `--qualifiers` sind möglich. |
| `approve-new --relation MISST_NICHT --family custom --base MISST --description "Verneint eine Messung" --polarity negative` | **Schreibt die neue Definition sofort in den Katalog**, vor dem Speichern der Aussagen. Wie `relation add`, hier mit `--relation-direction directed` oder `symmetric`. Optional `--modality`, `--inverse`, `--transitive`. |
| `reject --reason "Kein Beleg"` | Kandidat bleibt als abgelehnt dokumentiert. |
| `skip` | Entfernt die Entscheidung. Der Kandidat ist wieder offen und verhindert die Übernahme. |

`--qualifiers` erwartet ein JSON-Objekt. Beispiel in einer Shell mit einfachen Anführungszeichen um JSON ist `--qualifiers '{"subject_quantifier":"many"}'`. `{}` entfernt die Qualifikatoren. Beachte [gültige Felder und Bedeutungen](qualified-claims.md).

### `review decide-group JOB PROPOSAL --action map|approve-new|reject [FIELDS]`

Entscheidet über alle offenen Einträge der Gruppe. Prüfe zuerst, ob überall dieselbe Bedeutung vorliegt. Für neue Relationen gilt die sofortige Katalogänderung.

**Beispiel** · `analyze review decide-group JOB PRODUZIERT --action map --relation ERZEUGT` → Ordnet alle passenden Vorschläge gemeinsam zu.

### `review reject-blocked JOB`

Lehnt alle noch offenen technisch gesperrten Kandidaten ab. Sinnvolle korrigierbare Aussagen vorher bearbeiten.

**Beispiel** · `analyze review reject-blocked JOB` → Die übrigen Kategorien bleiben unverändert.

### `review discard JOB [--reason TEXT]`

Markiert einen Prüfauftrag als verworfen. Die Datei bleibt erhalten. Bereits gespeichertes Wissen wird dadurch nicht entfernt.

**Beispiel** · `analyze review discard JOB --reason "Neue Quelle"` → Der Auftrag entfällt aus der normalen Liste.

### `review commit JOB [--source-reliability N]`

Schreibt bis zu 500 freigegebene Aussagen atomar, sobald alle Entscheidungen vorliegen. Gib die Quellenzuverlässigkeit an, falls sie im Auftrag fehlt. Für Ollama muss die aktuelle Abschlussprüfung bestanden sein. Dieser Befehl schreibt ohne zusätzliches `--commit`.

**Beispiel** · `analyze review commit JOB --source-reliability 0.85` → `Gespeichert: 2 freigegebene Aussagen.`

### `review rollback JOB [--commit]`

Ermittelt aus dem Abschlussbericht die Rücknahme. Standard ist die Vorschau. Beim Ausführen wird zuvor eine Sicherung angelegt. Abweichende Bestände können die Rücknahme blockieren.

**Beispiel** · `analyze review rollback JOB` → `Rückroll-Vorschau: 2 Belege, 2 neue Kanten, 3 neue Knoten …`

<a id="ui"></a>

## 3D-Simulator

~~~powershell
.\scripts\start-visualizer.ps1 -Database "$env:NSS_DB" -Port 8765 -NoBrowser
~~~

~~~sh
sh scripts/start-visualizer.sh --db "$NSS_DB" --port 8765 --no-browser
~~~

- Ohne Argumente öffnet sich die Ansicht automatisch. `-NoBrowser` oder `--no-browser` unterdrückt das. Folge der ausgegebenen Adresse. Ein belegter Port kann zur Wiederverwendung einer passenden Instanz oder zur Wahl eines anderen Ports führen. Port 0 wählt einen freien Port.
- Linux und der direkte Aufruf `python ui/server.py` kennen zusätzlich `--host` und `--activity-dir`. Belasse den Host für persönliche Daten bei `127.0.0.1`. Die lokalen Lesezugriffe `/api/health`, `/api/graph?limit=100` und `/api/activity` liefern Status, Graph und Abrufspuren.
- Beispielausgabe ist `NSS 3D läuft auf http://127.0.0.1:8765/`. Die Datenbank wird für die Anzeige lesend geöffnet. Bis zu 2.500 Knoten, 8.000 Kanten und 5.002 Aktivitätsereignisse sind darstellbar. Ein fehlender Knoten kann auch an Filtern oder diesen Grenzen liegen.
- `F` öffnet die Suche. Knoten anklicken, ziehen zum Drehen, Mausrad bis 25×, Kategorien und Mindeststärke links. „Gesamtnetz“ zeigt die Struktur, „Letzte Anfrage“ die verfügbare Spur und „Live“ neue Abrufe. Nutze `ask` oder einen passenden MCP-Abruf mit derselben Datenbank und demselben Aktivitätsordner. [Beispiel und Screenshot](getting-started.md#b)

<a id="mcp"></a>

## MCP für andere Programme

~~~powershell
.\scripts\start-mcp.ps1
~~~

~~~sh
sh scripts/start-mcp.sh
~~~

Der Starter wartet auf JSON-RPC über Standardein- und -ausgabe. Ein MCP-Client startet den Prozess mit dem passenden Arbeitsverzeichnis und denselben Pfaden. Die alten Namen `neurofs_*` bleiben Teil der Schnittstelle. Beispiel für eine Werkzeuganfrage nach der Initialisierung. `tools/list` liefert alle aktuellen Parameterschemata.

~~~json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"neurofs_resolve","arguments":{"name":"Wärme"}}}
~~~

| Werkzeug | Beispielargumente | Wirkung |
|---|---|---|
| `neurofs_status` | `{}` | Datenbankstatus und lokale Pfade |
| `neurofs_database_check` | `{"full":true}` | Integritätsbericht |
| `neurofs_database_backup` | `{"path":"build/copy.db"}` | Schreibt eine Sicherung |
| `neurofs_relation_catalog` | `{}` | Katalog der Beziehungen |
| `neurofs_resolve` | `{"name":"Feuer","node_type":"concept"}` | Kanonische Treffer und Aliase |
| `neurofs_alias_add` | `{"node_id":24,"alias":"H2O","kind":"formula"}` | Speichert einen Alias |
| `neurofs_hygiene_audit` | `{}` | Dubletten und Kodierungsprobleme |
| `neurofs_learning_plan` | `Batch` | Vorschau der Änderungen |
| `neurofs_remember_batch` | `Batch` | Speichert alle Aussagen atomar |
| `neurofs_remember` | `Single` | Schreibt eine einzelne Beobachtung |
| `neurofs_recall` | `{"node_id":1,"depth":2}` | Beste Pfade zu Nachbarn |
| `neurofs_activate` | `{"node_name":"Feuer","activation_budget":128}` | Priorisierte Pfade |
| `neurofs_explain` | `{"edge_id":1}` | Belege zur Kante |
| `neurofs_answer` | `{"question":"Was erzeugt Feuer?"}` | Antwort aus dem Netz |
| `neurofs_context` | `{"question":"Feuer","limit":8}` | Strukturierter Kontext |
| `neurofs_optimize` | `{"vacuum":false}` | Führt Wartung aus |

**Batch** · `learning_plan` und `remember_batch` nutzen dasselbe Objekt. Rufe zuerst die Vorschau auf. Die Schreibwerkzeuge speichern direkt. Der Client muss die Freigabe vor ihrem Aufruf klären.

~~~json
{
  "source_kind": "example",
  "source_locator": "demo:sentence",
  "external_ref": "s1",
  "content": "Feuer erzeugt Wärme.",
  "source_reliability": 0.85,
  "claims": [{"subject_name":"Feuer","relation":"ERZEUGT","object_name":"Wärme"}]
}
~~~

**Single**

~~~json
{
  "source_kind": "example",
  "source_locator": "demo:sentence",
  "external_ref": "s1",
  "content": "Feuer erzeugt Wärme.",
  "source_reliability": 0.85,
  "subject_name": "Feuer",
  "relation": "ERZEUGT",
  "object_name": "Wärme"
}
~~~

Verwende `content` oder `content_hash`. Optional sind `source_name`, `independence_key` sowie pro Aussage `subject_type`, `object_type` (Standard `concept`), `qualifiers`, `stance` und `extraction_confidence`. [Protokolle und Beispiele](api-1.0.md)

MCP-Abrufe über `recall` und `activate` beginnen mit `node_id` oder `node_name` und optional `node_type`. Die Tiefe `depth` liegt bei 1 bis 8 (Standard 2), `limit` bei 1 bis 100 (Standard 20, bei Antwort und Kontext 12). `min_score` ist 0 bei Recall, sonst 0.05. Aktivierung, Antwort und Kontext unterstützen `activation_budget` (Standard 256), `relation_family`, `direction` und `recency_half_life_days`.

<a id="tools"></a>

## Bauen, verpacken und messen

Build, Paketbau und Lerntests benötigen den Quellbaum. Der Benchmark ist auch im Binärpaket enthalten. Unter Linux bei Bedarf `python3` für `python` einsetzen.

~~~powershell
.\scripts\build.ps1 -Tests
.\scripts\package.ps1 -OutputDirectory dist\trial -SkipBuild
~~~

~~~sh
sh scripts/build.sh --tests
sh scripts/package.sh --output dist/trial --skip-build
~~~

- `build` erzeugt den Release-Core in `build`. `-Tests` oder `--tests` (Linux auch `-t`) führt die Tests aus.
- `package` erstellt ein Windows-ZIP bzw. Linux-tar.gz und eine SHA-256-Datei. Standardziel ist `dist`. Ohne `-SkipBuild` bzw. `--skip-build` wird zuerst mit Tests gebaut. Verwende ein neues Ziel, um eine vorhandene Ausgabe zu behalten. Beispielausgabe ist `NSS 1.4.29 package: …`.
- Die Pakete enthalten Programm, Starter, 3D-Ansicht und Bedienungsanleitungen. Referenzdaten, historische Messprotokolle, Entwicklungsskripte und Tests sind teilweise nur im Quellbaum verlinkbar. Eine private Wissensdatenbank gehört nicht in das Paket.

### `python tools/nss_benchmark.py create|learn|measure --database FILE [OPTIONS]`

`create` baut ein synthetisches Netz, `learn` misst auch den Import durch den Core. Beide benötigen neue Dateien und führen anschließend Messungen aus. `measure` misst auf einer vorhandenen Testdatenbank. Ausschließlich isolierte Testdaten verwenden, da Abrufe Zugriffe zählen.

**Beispiel** · `python tools/nss_benchmark.py create --database build/bench.db --nodes 1000 --edges 3000 --runs 3` → Bericht zu Größe und Laufzeiten.

~~~sh
python tools/nss_benchmark.py learn --database build/import.db --claims 100 --batch-size 50
python tools/nss_benchmark.py measure --database build/bench.db --root-node 1 --json
~~~

~~~text
--neurofs BIN      --nodes 100000   --edges 1000000  --claims 10000
--batch-size 500   --root-node 1    --depth 2        --limit 20
--budget 256       --runs 7         --json
~~~

Die Zahlen im letzten Block sind Vorgaben. `--neurofs` benennt das Core-Programm. `--json` schaltet auf maschinenlesbare Ausgabe um. [Benchmarkverfahren](benchmark-1.0.md)

### `python tools/learning_evaluation.py freeze AUTHORING OUT`

Fixiert eine Referenzliste zur späteren Auswertung. Neues Ausgabeziel wählen.

**Beispiel** · `python tools/learning_evaluation.py freeze tests/data/steel-reference-v1.authoring.json build/ref.json` → Eingefrorene Referenzdatei.

### `python tools/learning_evaluation.py coverage REFERENCE ASSESSMENT REVIEW OUT`

Vergleicht Prüfliste und manuelle Zuordnungen mit der Referenz. Die Abdeckung sagt etwas über diese Stichprobe aus.

**Beispiel** · `python tools/learning_evaluation.py coverage tests/data/steel-reference-v1.json tests/data/steel-coverage-baseline-v1.json tests/data/steel-baseline-v1.review.json build/coverage.json` → Bericht über erfasste und fehlende Inhalte.

### `python tools/learning_evaluation.py stability FIXTURE --database DB --binary BIN --output DIR [--model MODEL] [--url URL] [--timeout N]`

Führt lokale Modellprüfungen in mehreren Varianten aus. Verwende ein neues Verzeichnis und einen passenden Datenbankstand. Standard ist `qwen3.5:9b` auf `http://127.0.0.1:11434` mit 900 Sekunden Wartezeit.

**Beispiel** · `python tools/learning_evaluation.py stability tests/data/steel-audit-probes-v1.json --database build/before.db --binary build/Release/nss.exe --output build/probes` → Messdateien für den Vergleich. [Versuchsaufbau](learning-evaluation.md)

<a id="env"></a>

## Dateien, Umgebung und Rückgabewerte

| Variable | Verwendung |
|---|---|
| `NSS_DB` | Absolute Datenbankdatei. Windows-Standard `%LOCALAPPDATA%\NSS\knowledge.db`, Linux `$XDG_DATA_HOME/nss/knowledge.db` oder `~/.local/share/nss/knowledge.db`. |
| `NSS_INGEST_HOME` | Prüfaufträge, Fortschritt, Berichte und Rücknahmesicherungen. Standard ist `ingestion` im normalen NSS-Datenordner, unabhängig von `NSS_DB`. |
| `NSS_ACTIVITY_DIR` | Spuren für „Live“ und „Letzte Anfrage“, standardmäßig `activity` neben der aktiven Datenbank. |
| `NSS_BIN` | Core-Pfad für Python und den Linux-Starter. `nss.ps1` sucht selbst in `build\Release`, `build` und `build\Debug`. |
| `NSS_PYTHON`, `NSS_ZIG` | Interpreter für Python-Starter bzw. alternativer Windows-Compiler. Der Windows-Visualizer ruft `python` aus dem Suchpfad auf. |
| `NSS_OLLAMA_URL`, `NSS_OLLAMA_MODEL`, `NSS_OLLAMA_TIMEOUT` | Vorgaben für Server, Modell und Zeitgrenze. Einzelne Befehlsoptionen haben Vorrang. |
| `NSS_OLLAMA_REVIEW_MODEL`, `NSS_AUTO_REVIEW_THRESHOLD` | Modell für die zweite Prüfung und Schwelle für automatische Entscheidungen. |

Ältere Installationen können bestehende Verzeichnisse `NeuroFS` bzw. `neurofs` nutzen, wenn am neuen Standardort noch keine Daten liegen. Die Starter `neurofs.ps1` und `neurofs.sh` bleiben erhalten. Verwende in neuer Konfiguration die Variablen mit `NSS_`.

**Rückgabewerte** · 0 bedeutet ausgeführter Befehl, einschließlich einer bloßen Vorschau. 1 kennzeichnet einen Fehler. `analyze` kann bei einem Direktimport mit Prüfbedarf 2 liefern, `ask` bei einer nicht eindeutig beantworteten Anfrage ebenfalls 2. Auch ungültige Python-Argumente können 2 liefern. Lies Fehlermeldung und Status. In PowerShell prüft `$LASTEXITCODE`, in der Shell `$?` den letzten Aufruf.

**Datenschutz** · Prüflisten, Aktivitätsspuren, Dateipfade und Sicherungen können persönliche Inhalte enthalten. Gib für eine Demonstration nur das Programm und die mitgelieferten Beispiele weiter. Prüfe bei eigenen Modellen, MCP-Clients und externen Analyseprogrammen, wohin Inhalte gelangen.
