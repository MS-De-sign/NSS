# NSS – Neural Storage System: Dokumentation

Diese Übersicht führt vom ersten Start bis zu den technischen Details von
NSS 1.4.29. Die README im Repository bleibt absichtlich eine kurze Startseite;
alle ausführlichen Erklärungen und Beispiele stehen hier unter `docs/`.

## Empfohlener Einstieg

1. [Installation und erste Schritte](getting-started.md)
2. [CLI-Befehle mit Ein- und Ausgabebeispielen](cli-1.0.md)
3. [Gedächtnisgestütztes Lernen](architecture-1.4.md)
4. [Lokale automatische Vorprüfung](architecture-1.3.md)
5. [Manuelle Lernprüfung](architecture-1.2.md)
6. [Lokale Textanalyse mit Ollama](architecture-1.1.md)
7. [Architektur des stabilen 1.0-Cores](architecture-1.0.md)
8. [Stabile Lern- und Abrufschnittstellen](api-1.0.md)
9. [Datenbankschema](database-schema.md)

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
| Gedächtnisgestütztes Lernen | [architecture-1.4.md](architecture-1.4.md) | neue Aussagen mit einem begrenzten vorhandenen Wissensausschnitt vergleichen |
| Großer fachlicher Lerntest | [validation-steel-5000.md](validation-steel-5000.md) | 5.000 Wörter über Stahl, Prüfliste, Korrekturen und isolierter Speichertest |
| Wissensabdeckung und Prüfstabilität | [learning-evaluation.md](learning-evaluation.md) | 90 feste Wissenseinheiten, 24 Modellgegenproben und fünf echte lokale Messläufe |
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
| Release 1.4 | [release-1.4.md](release-1.4.md) | read-only Gedächtnisabgleich und Lernklassifikation |
| Release 1.4.1 | [release-1.4.1.md](release-1.4.1.md) | Re-Review ohne erneute Extraktion und strengere automatische Prüfung |
| Release 1.4.2 | [release-1.4.2.md](release-1.4.2.md) | gruppierte Relationsprüfung, geprüfte Vorschläge und sichere Aufzählungen |
| Release 1.4.3 | [release-1.4.3.md](release-1.4.3.md) | quellengebundene Entscheidungen, sichtbare Polarität und atomarer Review-Rückbau |
| Release 1.4.4 | [release-1.4.4.md](release-1.4.4.md) | stabilere Relationsnamen, Antezedenzbelege und zusätzliche Auto-Annahmesperre |
| Release 1.4.5 | [release-1.4.5.md](release-1.4.5.md) | Re-Review gegen Originaldatei, exakte Belegreparatur und Modalitätsschutz |
| Release 1.4.6 | [release-1.4.6.md](release-1.4.6.md) | feste Richtungsprüfung für `WIRD_BEZEICHNET_ALS` |
| Release 1.4.7 | [release-1.4.7.md](release-1.4.7.md) | Rollen, Zwecke, Modalität und zusätzliche deutsche Sprachformen |
| Release 1.4.8 | [release-1.4.8.md](release-1.4.8.md) | gerichtete Zugehörigkeit, Klassen- und Kopularollen |
| Release 1.4.9 | [release-1.4.9.md](release-1.4.9.md) | Listenreichweite, Knotennamen und semantische Dubletten |
| Release 1.4.10 | [release-1.4.10.md](release-1.4.10.md) | Satzrollen, Einschränkungen, sichere Relationsabbildungen und Wald-Regressionslauf |
| Release 1.4.11 | [release-1.4.11.md](release-1.4.11.md) | Schutz vor Relationsübertragung, feste Wirkungsrichtung und koordinierte Eigennamen |
| Release 1.4.12 | [release-1.4.12.md](release-1.4.12.md) | stabile Relationsformen, aktive Richtung und weitgehend automatischer Wald-Re-Review |
| Release 1.4.13 | [release-1.4.13.md](release-1.4.13.md) | erhaltene Einschränkungen, aktive Entstehungsursachen und vollständig automatischer Gebirge-Re-Review |
| Release 1.4.14 | [release-1.4.14.md](release-1.4.14.md) | vollständige Einschränkungen, Genitivobjekte, Belegreparatur und stabiler zweiter Gebirge-Lauf |
| Release 1.4.15 | [release-1.4.15.md](release-1.4.15.md) | vollständige Entstehungslisten, Abschnittskontext und robuste Modellantworten |
| Release 1.4.16 | [release-1.4.16.md](release-1.4.16.md) | sichere Neuläufe und gezielte Abdeckungsprüfung übersehener Quellsätze |
| Release 1.4.17 | [release-1.4.17.md](release-1.4.17.md) | kanonische Begriffshinweise und getrennte Licht-/Strahlungsrelationen |
| Release 1.4.18 | [release-1.4.18.md](release-1.4.18.md) | passive Absorption, relative Benennungen und grammatische Knotennamen |
| Release 1.4.19 | [release-1.4.19.md](release-1.4.19.md) | Relativsatz-Passiv, genaue Satzrollen und stabile Relationsformen |
| Release 1.4.20 | [release-1.4.20.md](release-1.4.20.md) | vollständige Nominalphrasen, genaue Anaphern und Rollen-Nachlauf |
| Release 1.4.21 | [release-1.4.21.md](release-1.4.21.md) | begrenzte Rollen-Nachläufe und atomare Listeneinträge |
| Release 1.4.22 | [release-1.4.22.md](release-1.4.22.md) | zusammenhängende Quellphrasen, Knotengrammatik und stabile Listenfreigabe |
| Release 1.4.23 | [release-1.4.23.md](release-1.4.23.md) | Klammerphrasen, stabile Analysebeziehungen und sichere 0.95-Freigaben |
| Release 1.4.24 | [release-1.4.24.md](release-1.4.24.md) | grammatische Rollen, Streuungsmechanismen, Messverfahren und sichere Analyse-/Benennungsrelationen |
| Release 1.4.25 | [release-1.4.25.md](release-1.4.25.md) | qualifizierte Anaphern, Ereignissubjekte und wiederverwendbare Mechanismen |
| Release 1.4.26 | [release-1.4.26.md](release-1.4.26.md) | kompakter Relationskatalog, Selbstkantenschutz und qualifizierte Werte |
| Release 1.4.27 | [release-1.4.27.md](release-1.4.27.md) | eindeutige typübergreifende Wiederverwendung und kontrollierte Dublettenbereinigung |
| Release 1.4.28 | [release-1.4.28.md](release-1.4.28.md) | korrekte UTF-8-Ausgabe in Windows PowerShell und bei direkten Core-Aufrufen |
| Release 1.4.29 | [release-1.4.29.md](release-1.4.29.md) | unabhängige Abschlussprüfung vor dem atomaren Lernen |
| Entwicklungsgeschichte | [version-history.md](version-history.md) | Änderungen von 0.1 bis 1.4.29 |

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
docs/architecture-1.1.md → docs/architecture-1.2.md → docs/architecture-1.3.md → docs/architecture-1.4.md → docs/api-1.0.md
```

Wer einen gespeicherten Wert oder einen Aktivierungspfad verstehen möchte, verwendet:

```text
docs/database-schema.md → docs/architecture-0.3.md → docs/architecture-0.9.md
```

Alle Beispielausgaben sind als **Beispielausgabe** oder **gekürzt** gekennzeichnet.
IDs, Zeitstempel, Dateigrößen und Scores hängen von der jeweiligen Datenbank ab.

- [Molekül, Anzahl und Zusammensetzung](qualified-claims.md): strukturierte Aussageeigenschaften, Schema 2 und Beispiele.
