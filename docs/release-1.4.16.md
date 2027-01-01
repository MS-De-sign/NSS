# NSS 1.4.16 – Sichere Neuläufe und gezielte Abdeckungsprüfung

[English](release-1.4.16.en.md) · [Dokumentation](README.md)

NSS 1.4.16 verhindert, dass ein wiederholter Analysebefehl mehrere Minuten lokale
KI-Zeit verbraucht und anschließend trotzdem die ältere Prüfliste anzeigt. Außerdem
erhalten klar formulierte, im ersten Durchgang vollständig übersehene Quellsätze
eine begrenzte zweite Extraktionschance.

## Vorhandene Prüflisten werden sofort wiederverwendet

Quelle, Inhalt und Analyzer-Version bestimmen gemeinsam die normale Job-ID. Gibt es
dafür bereits eine vollständige Prüfliste, beendet NSS denselben `--review`-Aufruf
vor der ersten Ollama-Anfrage:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review
```

```text
NSS-Ingestion review_reused: 117 Kandidaten nicht gespeichert; Prüfung erforderlich
  Prüfliste: ...\<job-id>.review.json
  Bestehende Prüfliste erneut geladen (keine neue Ollama-Analyse)
```

Damit können Konsolenzahlen und gespeicherte Datei nicht mehr aus zwei verschiedenen
Modellläufen stammen.

## `--force` erzeugt einen getrennten Versuch

Soll Ollama denselben Text absichtlich erneut analysieren, wird `--force` ergänzt.
NSS überschreibt die alte Prüfliste nicht, sondern reserviert eine neue Kennung:

```text
erster Auftrag:      <job-id>
erzwungener Neulauf: <job-id>-r2
weiterer Neulauf:    <job-id>-r3
```

So lassen sich Modellschwankungen vergleichen, ohne ältere Kandidaten oder bereits
getroffene Entscheidungen zu verlieren.

## Gezielte Abdeckungsprüfung

Ein kleines lokales Modell kann trotz korrekter strukturierter Antwort einen
einzelnen eindeutigen Satz auslassen. NSS prüft deshalb nach der ersten Extraktion
die Satzabdeckung.

Ein Satz wird nur dann nachgereicht, wenn:

- er ein starkes, wiederverwendbares Relationssignal wie `verhindert`, `erzeugt`,
  `verursacht`, `besteht aus`, `führt zu`, `beeinflusst` oder `gehört zu` enthält,
- weder ein gültiger noch ein gesperrter Kandidat bereits einen Beleg aus diesem
  Satz besitzt,
- der Satz vollständig im aktuellen Quellabschnitt steht.

Der Nachlauf arbeitet weiterhin mit schemaerzwungener Ausgabe. Seine Kandidaten
durchlaufen dieselbe Kanonisierung, Richtungs-, Rollen-, Modalitäts-, Beleg- und
Zweitprüfung wie Kandidaten des ersten Durchgangs. Das Relationssignal selbst wird
niemals direkt als Wissen gespeichert.

Beispiel:

```text
So haben die Dämme am Fluss die Überflutung der Felder verhindert.
```

Wurde dieser Satz zunächst ausgelassen, erscheint während des Laufs:

```text
Abschnitt 9/12: Abdeckungsprüfung für 1 übersehene Quellaussage
```

Ein gültiges Ergebnis kann anschließend lauten:

```text
Dämme am Fluss --VERHINDERT--> Überflutung der Felder
```

Am Ende ist der zusätzliche Aufwand sichtbar:

```text
Abdeckungsprüfung: 1 Quellsatz in 1 gezielten Nachlauf
```

## Maschinenlesbare Diagnose

`neurofs-ingest-report/1` erhält ausschließlich optionale Felder:

```json
{
  "coverage_sentence_count": 1,
  "coverage_retry_count": 1,
  "existing_review_reused": false
}
```

Bei Wiederverwendung lautet `status` zusätzlich `review_reused` und
`existing_review_reused` ist `true`. Ältere Clients können alle neuen Felder
ignorieren.

## Kompatibilität

- Programmversion: `1.4.16`
- Extraktionsprompt: `nss-ollama-de-v20`
- Prüfprompt: `nss-ollama-review-de-v28`
- SQLite-Schema: unverändert Version 1
- stabile Analyzer-, Lern-, Review-, MCP- und Core-Schnittstellen: kompatibel
- keine Änderungen an bereits gespeicherten Wissensdaten
