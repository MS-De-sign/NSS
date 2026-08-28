# NSS – Neural Storage System: Dokumentation

Diese Übersicht führt vom ersten Start bis zu den technischen Details von
NSS 1.3.1. Die README im Repository bleibt absichtlich eine kurze Startseite;
alle ausführlichen Erklärungen und Beispiele stehen hier unter `docs/`.

## Empfohlener Einstieg

1. [Installation und erste Schritte](getting-started.md)
2. [CLI-Befehle mit Ein- und Ausgabebeispielen](cli-1.0.md)
3. [Lokale automatische Vorprüfung](architecture-1.3.md)
4. [Manuelle Lernprüfung](architecture-1.2.md)
5. [Lokale Textanalyse mit Ollama](architecture-1.1.md)
6. [Architektur des stabilen 1.0-Cores](architecture-1.0.md)
7. [Stabile Lern- und Abrufschnittstellen](api-1.0.md)
8. [Datenbankschema](database-schema.md)

## Themenübersicht

| Thema | Dokument | Enthaltenes Beispiel |
|---|---|---|
| Installation und Start | [getting-started.md](getting-started.md) | Feuer-Wissensnetz vom Build bis zur Antwort |
| Sämtliche Core-Befehlsgruppen | [cli-1.0.md](cli-1.0.md) | Befehle plus repräsentative Ausgaben |
| Evidenzbasiertes Lernen | [architecture-0.3.md](architecture-0.3.md) | Bestätigung und Widerspruch aus unabhängigen Quellen |
| Lokaler Betrieb und Wachstum | [architecture-0.4.md](architecture-0.4.md) | Status, Optimierung und Datenbankgröße |
| Textanalyse | [architecture-0.5.md](architecture-0.5.md) | Vorschau und bestätigter Dateiimport |
| Lokale KI-Analyse | [architecture-1.1.md](architecture-1.1.md) | vollständige Textdatei mit Ollama prüfen und lernen |
| Manuelle Lernprüfung | [architecture-1.2.md](architecture-1.2.md) | Kandidaten erlauben, bearbeiten, zuordnen oder ablehnen |
| Automatische Vorprüfung | [architecture-1.3.md](architecture-1.3.md) | sichere Kandidaten lokal vorentscheiden und nur Zweifelsfälle anzeigen |
| Nachvollziehbare Antworten | [architecture-0.6.md](architecture-0.6.md) | Direkte Fakten und indirekte Assoziationen |
| Relationskatalog | [architecture-0.7.md](architecture-0.7.md) | Kanonisierung von `KÖNNEN_VERURSACHEN` |
| Konzeptauflösung | [architecture-0.8.md](architecture-0.8.md) | Normalisierung, Alias, Reparatur und Merge-Plan |
| Assoziative Aktivierung | [architecture-0.9.md](architecture-0.9.md) | Budgetierte Suche mit Scores |
| Live-Visualisierung | [architecture-0.9.2.md](architecture-0.9.2.md) | Trace-Datei und Visualizer-Modi |
| Stabiler 1.0-Core | [architecture-1.0.md](architecture-1.0.md) | Atomarer Lernplan mit Commit |
| Analyzer- und MCP-Verträge | [api-1.0.md](api-1.0.md) | Lernmanifest und versionierter Bericht |
| Tabellen und Indizes | [database-schema.md](database-schema.md) | Beispielgraph und Kontrollabfragen |
| Leistungsmessung | [benchmark-1.0.md](benchmark-1.0.md) | Kleiner Testlauf und gemessener Millionengraph |
| Releasepakete | [release-1.0.md](release-1.0.md) | Paketbau, Prüfsumme und erster Start |
| Release 1.1 | [release-1.1.md](release-1.1.md) | Ollama-Schnelltest und Kompatibilität |
| Release 1.2 | [release-1.2.md](release-1.2.md) | manueller Prüfablauf und atomarer Lernabschluss |
| Release 1.2.1 | [release-1.2.1.md](release-1.2.1.md) | schnelleres Review und Wetter-Vergleichstest |
| Release 1.3 | [release-1.3.md](release-1.3.md) | lokale Zweitprüfung und konservative Auto-Entscheidungen |
| Release 1.3.1 | [release-1.3.1.md](release-1.3.1.md) | kompakte, begrenzte Auto-Prüfung und sichtbarer Fortschritt |
| Entwicklungsgeschichte | [version-history.md](version-history.md) | Änderungen von 0.1 bis 1.3.1 |

Die ausführbare Referenz des Schemas steht in [schema.sql](schema.sql). Sie enthält
am Ende kommentierte Beispielabfragen und kann unverändert durch SQLite ausgeführt
werden.

## Beispiel: Welche Seite brauche ich?

Wer lediglich anfangen möchte, verwendet:

```text
README.md → docs/getting-started.md → docs/cli-1.0.md
```

Wer NSS mit einer KI oder einem eigenen Analyzer verbinden möchte, verwendet:

```text
docs/architecture-1.1.md → docs/architecture-1.2.md → docs/architecture-1.3.md → docs/api-1.0.md
```

Wer einen gespeicherten Wert oder einen Aktivierungspfad verstehen möchte, verwendet:

```text
docs/database-schema.md → docs/architecture-0.3.md → docs/architecture-0.9.md
```

Alle Beispielausgaben sind als **Beispielausgabe** oder **gekürzt** gekennzeichnet.
IDs, Zeitstempel, Dateigrößen und Scores hängen von der jeweiligen Datenbank ab.
