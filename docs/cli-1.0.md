# NSS 1.3.1 – CLI-Befehle mit Beispielen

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

Freie Texte durch das lokal laufende Ollama-Modell analysieren und alle Kandidaten
für eine manuelle Entscheidung vormerken:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --review
```

Beispielausgabe, gekürzt:

```text
NSS-Ingestion review_required: 3 Kandidaten nicht gespeichert; Prüfung erforderlich
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Eindeutige Kandidaten mit einem zweiten lokalen Ollama-Durchlauf vorentscheiden:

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
0001: preview (12 Kandidaten, 8 auto-bestätigt, 2 auto-abgelehnt, 2 offen)
Lokale Auto-Prüfung: 8 bestätigt, 2 abgelehnt, 2 offen
```

Nur die offenen Kandidaten erscheinen anschließend im interaktiven Menü. Die
automatischen Entscheidungen sind in der Prüfliste sichtbar, ändern aber noch nicht
die Wissensdatenbank.

NSS 1.3.1 sendet dabei nur vorvalidierte Aussagen in Paketen von höchstens acht an
die Zweitprüfung. Technisch gesperrte Kandidaten werden protokolliert automatisch
abgelehnt, neue Relationen bleiben offen. Im Terminal wird der Fortschritt je
Abschnitt angezeigt. Nach einem Abbruch kann derselbe Befehl erneut gestartet werden;
bereits vollständig analysierte Abschnitte werden aus dem lokalen Zwischenstand
übernommen. `--force` beginnt bewusst wieder am Anfang.

Offene Aufträge werden aufgelistet und im Menü fortgesetzt:

```powershell
.\scripts\analyze.ps1 review list
.\scripts\analyze.ps1 review
```

```text
NSS 1.3.1 – lokale Vorprüfung und manuelle Lernkontrolle

[1] C:\wissen\feuer.txt · 3 offen / 3 gesamt
Auftrag auswählen oder Q:
```

Im Auftrag stehen je nach Kandidat diese Möglichkeiten zur Verfügung:

```text
[1] Erlauben  [2] Bearbeiten  [3] Ablehnen  [4] Später  [Q] Beenden
```

Unbekannte Relationen können einer vorhandenen Relation zugeordnet werden. Eine
wirklich neue Relation benötigt eine eigene globale Bestätigung. Das Erlauben der
Relation ändert sofort den Relationskatalog, lernt aber noch nicht den dazugehörigen
Claim. Alle übrigen Entscheidungen liegen nur in der Prüfliste. Sobald alle Punkte
entschieden sind, fragt NSS nach Quellenzuverlässigkeit und dem atomaren Lernabschluss.

Für Skripte sind dieselben Schritte nichtinteraktiv und als JSON verfügbar:

```powershell
.\scripts\analyze.ps1 review show <job-id> --json
.\scripts\analyze.ps1 review decide <job-id> c0001-claim-0001 `
  --action accept --json
.\scripts\analyze.ps1 review decide <job-id> c0001-relation-0001 `
  --action map --relation VERURSACHT --json
.\scripts\analyze.ps1 review decide <job-id> c0001-rejected-0001 `
  --action reject --reason "nicht ausreichend belegt" --json
.\scripts\analyze.ps1 review commit <job-id> `
  --source-reliability 0.85 --json
```

`edit` akzeptiert gezielte Änderungen über `--subject-name`, `--relation`,
`--object-name`, `--stance` und `--confidence`. `approve-new` benötigt zusätzlich
`--family`, `--base` und `--description`. `review list --all` zeigt auch
abgeschlossene Aufträge. Ein wiederholtes `review commit` ist idempotent.

Technisch bereits gesperrte Kandidaten lassen sich gesammelt ablehnen. Die
Einzelentscheidungen bleiben dabei erhalten und können mit `skip` wieder geöffnet
werden:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

Review-Aufträge werden beim Verwerfen nicht gelöscht, sondern nachvollziehbar als
`discarded` markiert:

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu importiert"
```

Anzeige und interaktives Menü können auf eine Kategorie begrenzt werden:

```powershell
.\scripts\analyze.ps1 review show <job-id> --category claim
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

Verfügbare Ollama-Optionen:

```text
--ollama-url URL          Standard: http://127.0.0.1:11434
--ollama-model NAME       Standard: qwen3.5:9b
--ollama-review-model NAME optionales Modell für den zweiten Prüfdurchlauf
--ollama-timeout SEKUNDEN Standard: 180 je Abschnitt
--auto-review             eindeutige Fälle lokal vorentscheiden; benötigt --review
--auto-review-threshold N Mindest-Prüfsicherheit; Standard: 0.98
--chunk-size ZEICHEN      Standard: 2400; Listen bleiben zeilenweise intakt
--source-reliability 0..1 Pflicht bei Ollama plus --commit
--review                  alle Kandidaten zur manuellen Prüfung vormerken
--commit                  vollständig validierten Batch direkt speichern
```

Bei unbekannten Relationen oder abgelehnten Claims lautet der Status
`review_required`. Der vollständige Auftrag bleibt atomar schreibgeschützt. Ein
Commit-Versuch endet mit Exitcode `2` und schreibt eine kompakte `.review.json`-Datei
in das NSS-Ingestion-Verzeichnis.

Der direkte Aufruf mit `--commit` bleibt für bestehende Automationen kompatibel.
Sobald eine Prüfung nötig wird, blockiert er weiterhin den gesamten Batch. Für
menschlich beaufsichtigtes Lernen ist `--review` der empfohlene Weg.

Die entsprechenden Umgebungsvariablen heißen `NSS_OLLAMA_URL`,
`NSS_OLLAMA_MODEL`, `NSS_OLLAMA_REVIEW_MODEL`, `NSS_OLLAMA_TIMEOUT` und
`NSS_AUTO_REVIEW_THRESHOLD`. Einrichtung, Datenschutz,
Identitätsschutz und Fehlerbilder beschreibt
[`architecture-1.1.md`](architecture-1.1.md). Der vollständige Prüfablauf steht in
[`architecture-1.2.md`](architecture-1.2.md).
Die automatische Vorprüfung ist in
[`architecture-1.3.md`](architecture-1.3.md) vollständig beschrieben.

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
