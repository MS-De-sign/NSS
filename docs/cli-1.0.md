# NSS 1.1 – CLI-Befehle mit Beispielen

Dieses Dokument erklärt die öffentlichen Befehle des C++-Cores und die mitgelieferten
Starter. Ausgaben sind repräsentativ und teilweise gekürzt. IDs, Scores, Zeitstempel
und Dateigrößen hängen von der Datenbank ab.

## Aufruf, Datenbank und JSON

Windows verwendet gewöhnlich:

```powershell
.\scripts\nss.ps1 <Befehl>
```

Linux verwendet:

```bash
sh scripts/nss.sh <Befehl>
```

Ein eigener Datenbankpfad kann über `NSS_DB` gesetzt werden. Wer den Core direkt
aufruft, kann zusätzlich `--db PATH` angeben. `--json` liefert maschinenlesbare
Ausgaben:

```powershell
.\scripts\nss.ps1 --json database version
```

```json
{"schema_version":1,"supported_schema_version":1}
```

## Nodes

### Node bewusst neu anlegen

```powershell
.\scripts\nss.ps1 node create concept Feuer
```

```text
node 1 [concept] Feuer
```

`create` lehnt eine bereits vorhandene Kombination aus Typ und normalisiertem Namen
ab. Für normale Imports ist `get-or-create` geeigneter.

### Vorhandenen Node wiederverwenden

```powershell
.\scripts\nss.ps1 node get-or-create concept " Feuer "
.\scripts\nss.ps1 node get-or-create concept FEUER
```

Beide Aufrufe liefern beispielsweise:

```text
node 1 [concept] Feuer
```

Trimmen und Groß-/Kleinschreibung erzeugen keine Dublette. Der zuerst gespeicherte
Anzeigename bleibt erhalten.

### Exakten Typ und Namen suchen

```powershell
.\scripts\nss.ps1 node find concept feuer
```

```text
1  concept  Feuer
```

### Typübergreifend auflösen

```powershell
.\scripts\nss.ps1 node resolve "WÄRME"
.\scripts\nss.ps1 node resolve Bank --type concept
```

Beispiel für einen eindeutigen Treffer:

```json
node 2 [concept] Wärme via=canonical
```

Mehrere Kandidaten werden als Mehrdeutigkeit zurückgegeben und niemals automatisch
verschmolzen.

## Aliasse, Reparatur und Merge

```powershell
.\scripts\nss.ps1 node alias add 2 Hitzeenergie --kind synonym
.\scripts\nss.ps1 node alias list 2
```

```text
1  synonym  Hitzeenergie
```

Ein Alias ist eine kuratierte Suchhilfe und keine Wissenskante.

Kodierungsprobleme zunächst nur anzeigen:

```powershell
.\scripts\nss.ps1 node repair list
.\scripts\nss.ps1 node repair 42
```

Erst diese Form schreibt:

```powershell
.\scripts\nss.ps1 node repair 42 --commit
```

Auch eine Zusammenführung besitzt zwingend Vorschau und Commit:

```powershell
.\scripts\nss.ps1 node merge 42 2
.\scripts\nss.ps1 node merge 42 2 --commit
```

Die Vorschau nennt betroffene Edges, mögliche Dubletten, Selbstkanten und
Evidenzkonflikte. Ein unsicherer Merge wird abgelehnt.

## Relationskatalog

```powershell
.\scripts\nss.ps1 relation list
.\scripts\nss.ps1 relation describe KÖNNEN_VERURSACHEN
```

Beispielausgabe, gekürzt:

```text
KANN_VERURSACHEN family=causal base=VERURSACHT modality=possible
polarity=positive direction=directed transitive=no
```

Die grammatische Variante wird kanonisiert. `KANN_VERURSACHEN` bleibt trotzdem eine
andere Aussage als das sichere `VERURSACHT`.

### Einen geprüften Relationstyp freigeben

Eine vom Analyzer vorgeschlagene, wirklich neue Bedeutung wird erst nach fachlicher
Prüfung aufgenommen:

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

Ohne `--commit` wird nichts angelegt. Der Core lehnt unter anderem Dubletten,
Ziffern, mehr als drei Wörter und Namen über 40 Zeichen ab. Die fachliche Bedeutung
von Familie, Basisrelation, Richtung und Gegenrelation muss ein Mensch festlegen.

## Kanten manuell anlegen

```powershell
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
```

```text
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
```

Die Richtung ist Teil der Aussage. Mehrere verschiedene Relationen zwischen
demselben Knotenpaar sind erlaubt; eine identische Edge wird nicht doppelt angelegt.

## Quellen und Informationsobjekte

Eine Quelle beschreibt die allgemeine Herkunft:

```powershell
.\scripts\nss.ps1 source get-or-create document wissen/feuer.txt `
  --name "Feuertext" --independence-key herausgeber-a --reliability 0.9
```

```text
source 1 document wissen/feuer.txt reliability=0.9 independence_key=herausgeber-a
```

Eine konkrete Quellenversion erhält einen Hash:

```powershell
.\scripts\nss.ps1 item get-or-create 1 abschnitt-1 sha256:abc123
```

```text
item 1 source=1 ref=abschnitt-1 hash=sha256:abc123
```

Die Zuverlässigkeit einer Quelle kann kontrolliert geändert werden:

```powershell
.\scripts\nss.ps1 source reliability 1 0.8
```

Betroffene Edge-Werte werden anschließend aus allen Evidenzen neu berechnet.

## Evidenz hinzufügen und erklären

Unterstützung:

```powershell
.\scripts\nss.ps1 evidence observe 1 1 2 ERZEUGT support --confidence 0.95
```

Widerspruch aus einem anderen Informationsobjekt:

```powershell
.\scripts\nss.ps1 evidence observe 2 1 2 ERZEUGT contradict --confidence 0.7
```

Anschließend lassen sich die Belege einer Edge anzeigen:

```powershell
.\scripts\nss.ps1 evidence list 1
.\scripts\nss.ps1 evidence explain 1
```

Beispielausgabe, gekürzt:

```text
edge 1: Feuer --ERZEUGT--> Wärme
support=1 contradict=1 confidence=0.84
source=document:wissen/feuer.txt stance=support extraction_confidence=0.95
source=document:wissen/gegenbeispiel.txt stance=contradict extraction_confidence=0.70
```

Widerspruch löscht die Aussage oder die ursprüngliche Quelle nicht.

## Atomare Lern-Batches

Ein Manifest bündelt Quelle, Quellenversion und Claims:

```json
{
  "protocol": "neurofs-learn/1",
  "source": {
    "kind": "document",
    "locator": "wissen/feuer.txt",
    "independence_key": "herausgeber-a",
    "reliability": 0.9
  },
  "item": {
    "external_ref": "abschnitt-1",
    "content_hash": "sha256:abc123"
  },
  "claims": [
    {
      "subject_name": "Feuer",
      "relation": "ERZEUGT",
      "object_name": "Wärme",
      "stance": "support",
      "extraction_confidence": 0.95
    }
  ]
}
```

Vorschau:

```powershell
.\scripts\nss.ps1 --json learn batch .\learn.json
```

```json
{
  "protocol":"neurofs-learn-report/1",
  "committed":false,
  "changes":{"new_nodes":2,"new_edges":1,"new_evidence":1},
  "claim_count":1
}
```

Bestätigtes Speichern:

```powershell
.\scripts\nss.ps1 --json learn batch .\learn.json --commit
```

Im Erfolgsbericht ist `committed` nun `true`. Ist nur ein Claim ungültig, wird der
gesamte Batch zurückgerollt.

## Recall

```powershell
.\scripts\nss.ps1 recall 1 --depth 3 --limit 20 --min-score 0.05
```

```text
2  concept  Wärme    score=0.900000  depth=1
3  concept  Heizung  score=0.581400  depth=2
```

Der Pfadscore ist das Produkt aus `weight × confidence` aller Kanten. Ab der zweiten
Tiefe kommt je zusätzlichem Schritt der Faktor `0.85` hinzu. Zyklen sind nicht
zulässig; pro Zielknoten bleibt nur der beste Pfad.

Eine Laufzeitspur kann explizit geschrieben werden:

```powershell
.\scripts\nss.ps1 recall 1 --depth 2 --trace .\build\recall.jsonl
```

## Budgetierte Aktivierung

```powershell
.\scripts\nss.ps1 activate 1 --depth 3 --limit 20 --min-score 0.05 `
  --budget 256 --family causal --direction both
```

```text
activation root=1 evaluated=18/256 budget_exhausted=no
2  concept  Wärme  ->ERZEUGT  family=causal modality=asserted score=...
```

`--direction out` folgt nur ausgehenden, `in` nur eingehenden und `both` beiden
Richtungen. `--recency-half-life-days 30` kann zeitkritische Abfragen gewichten,
ohne gespeicherte Werte zu verändern.

## Datenbankstatus und Wartung

```powershell
.\scripts\nss.ps1 database stats
```

```text
nodes=3 edges=2 sources=1 items=1 evidence=2
database_bytes=... wal_bytes=... reclaimable_bytes=...
```

Schnelle oder vollständige Integritätsprüfung:

```powershell
.\scripts\nss.ps1 database check
.\scripts\nss.ps1 database check --full
```

```text
database check passed: mode=full schema=1 foreign_key_violations=0
```

Online-Backup:

```powershell
.\scripts\nss.ps1 database backup .\backup\wissen.db
```

Restore zunächst nur prüfen und anschließend bewusst bestätigen:

```powershell
.\scripts\nss.ps1 database restore .\backup\wissen.db
.\scripts\nss.ps1 database restore .\backup\wissen.db --commit
```

Vor dem Commit legt NSS automatisch eine geprüfte Pre-Restore-Sicherung an.

Planerstatistiken aktualisieren und optional freie Seiten zurückgeben:

```powershell
.\scripts\nss.ps1 database optimize
.\scripts\nss.ps1 database optimize --vacuum
```

`--vacuum` benötigt exklusiven Zugriff und vorübergehend zusätzlichen Speicher.

## Textanalyse, Antwort, MCP und Visualizer

Text nur prüfen:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt
```

Nach Prüfung übernehmen:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --commit
```

Freie Texte durch das lokal laufende Ollama-Modell analysieren, weiterhin zunächst
nur als Vorschau:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b
```

Beispielausgabe:

```text
NSS-Ingestion preview: 3 Aussagen Vorschau
  0001: preview (3 Aussagen)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
    Feuer --BENOETIGT--> Sauerstoff
```

Erst diese Form speichert die validierten Claims samt Quelle und Evidenz. Die
Quellenzuverlässigkeit ist bei Ollama-Commits Pflicht und darf nicht vom Modell
selbst geschätzt werden:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama `
  --source-reliability 0.85 `
  --commit
```

Verfügbare Ollama-Optionen:

```text
--ollama-url URL          Standard: http://127.0.0.1:11434
--ollama-model NAME       Standard: qwen3.5:9b
--ollama-timeout SEKUNDEN Standard: 180 je Abschnitt
--chunk-size ZEICHEN      Standard: 3500
--source-reliability 0..1 Pflicht bei Ollama plus --commit
```

Bei unbekannten Relationen oder abgelehnten Claims lautet der Status
`review_required`. Der vollständige Auftrag bleibt atomar schreibgeschützt. Ein
Commit-Versuch endet mit Exitcode `2` und schreibt eine kompakte `.review.json`-Datei
in das NSS-Ingestion-Verzeichnis.

Die entsprechenden Umgebungsvariablen heißen `NSS_OLLAMA_URL`,
`NSS_OLLAMA_MODEL` und `NSS_OLLAMA_TIMEOUT`. Einrichtung, Datenschutz,
Identitätsschutz und Fehlerbilder beschreibt
[`architecture-1.1.md`](architecture-1.1.md).

Antwort aus vorhandenem Wissen:

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 12
```

MCP-Server beziehungsweise Visualizer starten:

```powershell
.\scripts\start-mcp.ps1
.\scripts\start-visualizer.ps1
```

Der Visualizer ist normalerweise unter `http://127.0.0.1:8765` erreichbar. MCP
kommuniziert über STDIO und wird gewöhnlich durch den verbundenen Client gestartet.

## Hilfe anzeigen

```powershell
.\build\Release\nss.exe --help
python .\tools\nss_ingest.py text --help
python .\tools\nss_answer.py --help
python .\tools\nss_benchmark.py --help
```

Für Architektur und Sicherheitsgrenzen siehe [architecture-1.0.md](architecture-1.0.md),
für Protokollfelder [api-1.0.md](api-1.0.md).
