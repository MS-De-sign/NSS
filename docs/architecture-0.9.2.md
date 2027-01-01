# NeuroFS 0.9.2: sichtbare Aktivierungsbahnen

[English](architecture-0.9.2.en.md) · [Dokumentation](README.md)

Version 0.9.2 ergänzt die assoziative Aktivierung aus 0.9 um eine beobachtbare,
begrenzte Laufzeitspur. Sie erklärt, welche Kanten eine Anfrage tatsächlich prüft
und welche Kandidaten zu diesem Zeitpunkt als stärkster Pfad übernommen werden.

## Trennung von Wissen und Laufzeit

Aktivierungsereignisse sind keine fachlichen Aussagen. Sie werden deshalb weder als
Node noch als Edge in `knowledge.db` gespeichert. Der standardmäßige Laufzeitspeicher
liegt daneben im Verzeichnis `activity`:

```text
activity/
  current.json       Status der aktuellen oder zuletzt beendeten Anfrage
  latest.json        vollständige letzte erfolgreiche Anfrage
  runs/
    <run-id>.jsonl   sofort geschriebene Traversierungsereignisse
```

Unter Windows ist dies standardmäßig `%LOCALAPPDATA%\NeuroFS\activity`, unter
Linux `${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/activity`. Visualizer und
MCP-Server leiten den Ort aus demselben plattformspezifischen Datenbankpfad ab.

Es bleiben höchstens zwei JSONL-Dateien erhalten. Ein Lauf zeichnet höchstens 5000
Kantenereignisse auf; die Abschlussinformation kennzeichnet eine begrenzte Spur mit
`truncated=true`. Die Berechnung selbst läuft auch danach bis zum eingestellten
Aktivierungsbudget weiter.

## Ereignismodell

Der optionale `TraversalObserver` des C++-Cores erhält für jede semantisch zulässige,
zyklusfreie Kantenprüfung:

- Kanten-ID und gespeicherte Endpunkte,
- aktuellen Ausgangsknoten und erreichten Zielknoten,
- Score und Pfadtiefe,
- `accepted`, wenn dieser Weg den bisher besten Pfad zum Ziel verbessert.

Die CLI-Option `--trace PATH` schreibt daraus zeilenweise JSON und leert den Stream
nach jedem Ereignis. Dadurch kann ein zweiter Prozess die Datei schon während der
Traversierung lesen. `recall` und `activate` unterstützen dieselbe Spurform.

## MCP-Lebenszyklus

Die MCP-Werkzeuge `neurofs_recall`, `neurofs_activate`, `neurofs_answer` und
`neurofs_context` sowie seit NSS 1.1 auch `scripts/ask.ps1` und `scripts/ask.sh`
starten jeweils eine Activity-Run-ID. Vor dem Core-Aufruf wird
`current.json` atomar auf `running` gesetzt. Der Core schreibt die Kantenereignisse
in die zugehörige JSONL-Datei. Nach Erfolg werden Zusammenfassung und Ereignisse
atomar in `latest.json` übernommen; bei einem Fehler bleibt der Fehler nur im
aktuellen Lauf sichtbar und überschreibt nicht die letzte erfolgreiche Anfrage.

## Visualizer-Modi

- `Gesamtnetz` verwendet Typfilter und Mindeststärke wie bisher.
- `Letzte Anfrage` beschränkt die Ansicht auf sämtliche Knoten und Kanten der letzten
  Spur. Der Startknoten ist orange, akzeptierte Pfade sind cyan und geprüfte
  Alternativen violett gestrichelt.
- `Live` pollt `/api/activity` in kurzen Abständen. Laufende Ereignisse erscheinen
  sofort. Ist eine Anfrage schneller als das Polling, wird dieselbe Reihenfolge mit
  kurzen Abständen wiedergegeben.

Lichtimpulse laufen in der gemeldeten Traversierungsrichtung. Die Darstellung
ändert keine Gewichte, Confidence-Werte, Evidenzen oder Identitäten. Bestehende
Zugriffsmetadaten werden weiterhin ausschließlich nach den Regeln des aufgerufenen
`recall` beziehungsweise `activate` aktualisiert.

## Grenzen

- Die Standardintegration erfasst Abfragen über den NSS-MCP-Server und die
  `ask`-Starter. Direkte Core-Aufrufe werden nur mit ausdrücklich gesetztem
  `--trace PATH` aufgezeichnet; sie erzeugen keinen Visualizer-Laufdatensatz.
- Die Spur zeigt geprüfte Kanten und Bestpfadentscheidungen, aber keine neue
  semantische Wahrheit.
- Bei mehr als 5000 aufgezeichneten Kanten bleibt die Zusammenfassung vollständig,
  während die visuelle Einzelspur begrenzt wird.

## Praxisbeispiel: CLI-Traversierung sichtbar machen

Direkte CLI-Aufrufe erhalten nur mit `--trace` eine Aktivitätsspur:

```powershell
.\scripts\neurofs.ps1 activate 1 --depth 2 --budget 100 `
  --trace .\build\activity-example.jsonl
```

Eine Zeile der Datei sieht beispielsweise so aus:

```json
{"edge_id":4,"from_node_id":1,"to_node_id":2,"depth":1,"score":0.9,"accepted":true}
```

Der normale Visualizer-Start lautet:

```powershell
.\scripts\start-visualizer.ps1
```

Anfragen über MCP oder `scripts/ask.ps1` beziehungsweise `scripts/ask.sh` füllen
`current.json` und `latest.json` automatisch. Im Modus
**Letzte Anfrage** wird die fertige Spur angezeigt; **Live** spielt dieselben
Ereignisse während beziehungsweise unmittelbar nach dem Lauf in Reihenfolge ab.
