# NeuroFS 0.4: lokaler Betrieb und kontrolliertes Wachstum

[English](architecture-0.4.en.md) · [Dokumentation](README.md)

Version 0.4 verbindet den weiterhin KI-unabhängigen Core über einen lokalen
MCP-Server mit Agenten wie Codex. Gleichzeitig macht sie das Wachstum der
Wissensdatenbank sichtbar und wartbar.

## Was tatsächlich in SQLite liegt

NeuroFS speichert keine vollständigen Webseiten, PDFs, Bilder oder Gespräche in der
Wissensdatenbank. Ein vorgeschalteter Analyzer liest den Rohinhalt und übergibt nur:

- normalisierte Konzepte,
- gerichtete, typisierte Aussagen,
- Gewicht und Confidence,
- Quellenkennung, Fundstelle und Inhaltshash,
- unterstützende oder widersprechende Evidenz.

Rohdaten bleiben in ihrem ursprünglichen System oder einem späteren getrennten
Blob-Store. Dadurch wächst SQLite mit der Zahl der erkannten Aussagen und Belege,
nicht mit der Größe aller Quelldateien.

```text
Wachstum = Nodes + Edges + Informationsobjekte + Evidenzdatensätze
```

`edge_evidence` wird langfristig gewöhnlich die größte Tabelle. Jeder Datensatz ist
aber klein und über IDs mit Quelle, Informationsobjekt und Edge verbunden.

## Maßnahmen in 0.4

- Inhaltsversionen und Evidenz bleiben idempotent; identische Importe erhöhen die
  Datensatzmenge nicht erneut.
- Kanten- und Evidenzabfragen besitzen passende Indizes. Der neue Index auf
  `(information_item_id, edge_id)` beschleunigt Rückwärtsabfragen von Quellen zu
  betroffenen Aussagen.
- SQLite läuft für dateibasierte Datenbanken im WAL-Modus mit `synchronous=NORMAL`,
  einem fünfsekündigen Busy-Timeout und Fremdschlüsselprüfung.
- `database stats` meldet Datensatzanzahlen, Datei-/WAL-Größe, reservierte Seiten und
  potenziell rückgewinnbaren Platz.
- `database optimize` aktualisiert SQLite-interne Planerstatistiken.
- `database optimize --vacuum` schreibt die Datenbank kompakt neu und gibt freie
  Seiten an das Dateisystem zurück. Es löscht keine fachlichen Datensätze, benötigt
  währenddessen aber exklusiven Zugriff und vorübergehend zusätzlichen Speicher.
- Recall-Ausgaben können mit `--limit` und `--min-score` begrenzt werden. Nur Kanten
  in den tatsächlich zurückgegebenen Bestpfaden erhalten Zugriffsmetadaten.

0.4 löscht oder verdichtet keine Evidenz automatisch. Eine stille Löschung würde die
Nachvollziehbarkeit und spätere Neuberechnung bei geänderter Quellenzuverlässigkeit
zerstören. Für sehr große Installationen ist später ein explizites Zwei-Stufen-Modell
vorgesehen: aktive Detail-Evidenz in der Hauptdatenbank, ältere Evidenz in einem
komprimierten, weiterhin adressierbaren Archiv. Eine solche Archivierung muss eine
eigene, prüfbare Operation sein.

## Lokale MCP-Schnittstelle

`tools/neurofs_mcp.py` implementiert einen lokalen STDIO-MCP-Server ohne zusätzliche
Python-Pakete. Er startet den kompilierten Core pro Operation und verwendet standardmäßig
den lokalen Anwendungsdatenordner, unter Windows also
`%LOCALAPPDATA%\NeuroFS\knowledge.db`. Die Pfade können über `NEUROFS_BIN` und
`NEUROFS_DB` geändert werden.

Werkzeuge:

| Werkzeug | Zweck |
|---|---|
| `neurofs_status` | Mengen und Speicherverbrauch anzeigen |
| `neurofs_remember` | genau eine quellenbelegte Aussage speichern |
| `neurofs_remember_batch` | bis zu 500 Aussagen eines Informationsobjekts gemeinsam übergeben |
| `neurofs_recall` | direkte und indirekte Assoziationen abrufen |
| `neurofs_explain` | Support und Widerspruch mit Herkunft erklären |
| `neurofs_optimize` | SQLite pflegen und optional kompakt neu schreiben |

`neurofs_remember` darf optional den analysierten Text erhalten, um lokal einen
SHA-256-Hash zu berechnen. Der Text selbst wird nicht persistiert.
Für Dokumente mit mehreren Aussagen reduziert `neurofs_remember_batch` die Zahl der
MCP-Aufrufe und verwendet Quelle, Informationsobjekt und bereits aufgelöste Nodes
innerhalb des Batches erneut.

Recall ist fachlich lesend, aktualisiert aber weiterhin `access_count` und
`last_access`; das MCP-Werkzeug ist deshalb nicht als technisch read-only markiert.

## Identitätsgrenze

Der MCP-Server gibt dem Agenten bereits beim Initialisieren die verbindliche Regel:

> Ähnlichkeit, gemeinsame Nachbarn und Multi-Hop-Recall erzeugen niemals Identität.

`Feuer -> Wärme <- Heizung` kann `Heizung` als indirekte Assoziation von `Feuer`
aktivieren. Die beiden Nodes bleiben verschieden. Auch eine gespeicherte Relation
namens `IST` ist lediglich eine quellenbelegte Behauptung zwischen zwei IDs und führt
keine Verschmelzung aus.

## Skalierungsgrenze

SQLite ist für einen lokalen Core und sehr viele kompakte Datensätze geeignet. Wenn
gleichzeitige Schreiber, Datenmengen im Milliardenbereich oder verteilte Verarbeitung
erforderlich werden, bleibt das fachliche Modell erhalten, während der Storage-Adapter
ausgetauscht oder nach Wissensraum partitioniert werden kann. Diese Verteilung ist
nicht Bestandteil von 0.4.

## Praxisbeispiel: Wachstum prüfen und pflegen

```powershell
.\scripts\neurofs.ps1 database stats
```

Beispielausgabe, gekürzt:

```text
nodes=12500 edges=28400 sources=73 items=912 evidence=30110
database_bytes=9437184 wal_bytes=0 reclaimable_bytes=327680
```

`reclaimable_bytes` zeigt freien Platz innerhalb der SQLite-Datei. Zunächst werden
nur die Planerstatistiken aktualisiert:

```powershell
.\scripts\neurofs.ps1 database optimize
```

Erst wenn der Platz tatsächlich an das Dateisystem zurückgegeben werden soll und
exklusiver Zugriff möglich ist:

```powershell
.\scripts\neurofs.ps1 database optimize --vacuum
```

Die Datensatzanzahlen bleiben dabei unverändert. Nur die physische Anordnung und
gegebenenfalls die Dateigröße ändern sich.
