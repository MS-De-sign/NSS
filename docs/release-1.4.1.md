# NSS 1.4.1 – Prüfen ohne erneute Extraktion

[English](release-1.4.1.en.md) · [Dokumentation](README.md)

NSS 1.4.1 verbessert den beaufsichtigten lokalen Lernprozess anhand eines realen
Klimadokuments mit 49 Abschnitten und 790 erzeugten Kandidaten. Schwerpunkt ist
nicht eine neue Gedächtnisfunktion, sondern weniger manuelle Arbeit bei mindestens
gleichem Schutz der Wissensdatenbank.

## Re-Review

Eine noch nicht manuell bearbeitete Prüfliste kann mit den aktuellen Regeln erneut
bewertet werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Der Befehl verwendet die bereits gespeicherten Kandidaten, Belege und
Kontextausschnitte. Er ruft nur Gedächtnisabgleich und Zweitprüfung auf. Die erste
Ollama-Extraktion wird nicht wiederholt und die Ausgabe bestätigt deshalb:

```text
Re-Review <neue-job-id>: <offen> offen / <gesamt> gesamt
  Erneute Extraktionen: 0
  Prüfliste: ...\ingestion\<neue-job-id>.review.json
  Laufzeit Re-Review: 00:04:12.345 (252.345 Sekunden)
```

Die neue Datei enthält `parent_job_id`; die Ausgangsdatei bleibt unverändert. Ein
identischer zweiter Aufruf verwendet die schon erzeugte abgeleitete Prüfliste und
kennzeichnet dies mit `Bestehende Prüfliste erneut geladen`. Seine Laufzeit
misst dann nur das Laden des Ergebnisses, nicht den ursprünglichen Re-Review.

Antwortet das lokale Modell trotz automatischer Wiederholungen mit unvollständigem
JSON, bricht der gesamte Re-Review nicht mehr ab. Der betroffene Kandidat bleibt
sicher zur manuellen Prüfung offen und die übrigen Abschnitte werden weiter geprüft.
Die Zusammenfassung weist diese Fälle gesondert aus:

```text
Wegen unvollständiger Modellantwort manuell offen: 1
```

## Strengere Gedächtnisklassifikation

Die lokale KI darf die Einordnung nicht mehr frei über den gelesenen Snapshot
hinaus erweitern:

- nur eine belegte exakte Kante kann `supports_existing` oder
  `contradicts_existing` erzeugen,
- eine im Relationskatalog deklarierte Gegenrichtung gilt ebenfalls als exakte
  semantische Verbindung,
- Nachbarkanten führen höchstens zu `related_existing`,
- ohne passende gespeicherte Knoten bleibt der Kandidat `new`,
- abweichende Modellklassifikationen werden sichtbar verworfen.

Quellprüfung und Gedächtniseinordnung bleiben getrennt. Vorwissen kann daher
weiterhin weder einen unbelegten Claim bestätigen noch ein neues Thema blockieren.

## Deduplizierung und sichere Relationszuordnung

Identische Tripel werden pro Lernauftrag nur einmal vorgelegt. Bis zu acht weitere
Belege bleiben am erhaltenen Kandidaten sichtbar. Häufige, eindeutig gleichbedeutende
Relationsvarianten werden vor der Zweitprüfung normalisiert, beispielsweise:

```text
IST_TEIL_VON       → TEIL_VON
UMFASST            → ENTHAELT
GRUENDET_SICH_AUF  → BASIERT_AUF
FUNKTIONIERT_ALS   → DIENT_ALS
```

Unklare Bedeutungsänderungen bleiben Relationsvorschläge und werden nicht allein
aufgrund ähnlicher Schreibweise automatisch zugeordnet.

## Zusätzliche Strukturprüfungen

NSS sperrt nun unter anderem:

- nicht geschlossene Klammern und abgebrochene Zahlenphrasen,
- Satzteile, die mit einem kleingeschriebenen Verb oder Füllwort enden,
- reine Zahlen ohne Mengen- oder Zeitbezeichnung,
- beim Aufteilen verlorene gemeinsame Bezugswörter.

Beispiel:

```text
Falsch: radiometrische Datierung --ERMOEGLICHT--> vulkanogener Sedimente
```

Der Kandidat bleibt gesperrt, bis daraus ein vollständiges Objekt wie
`absolute Altersbestimmung vulkanogener Sedimente` gebildet wurde.

## Messung am Klimatest

Die rein deterministische 1.4.1-Vorprüfung wurde lesend auf die vorhandene
790-Kandidaten-Prüfliste angewendet, ohne Ollama oder die Datenbank aufzurufen:

```text
vorher: 790 Kandidaten, 123 offene Relationsvorschläge
danach: 748 Kandidaten,  62 offene Relationsvorschläge
zusammengeführt: 43 doppelte Kandidaten
```

Diese Messung bewertet noch nicht die anschließenden Entscheidungen des lokalen
Modells. Sie zeigt ausschließlich die reproduzierbare Wirkung der neuen Regeln.

## Kompatibilität

Die SQLite-Schemaversion, Lernprotokolle und Core-Befehle bleiben unverändert.
NSS 1.4.1 verwendet `nss-ollama-de-v8` für neue Extraktionen und
`nss-ollama-review-de-v8` für die lokale Zweitprüfung.
