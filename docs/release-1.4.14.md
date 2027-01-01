# NSS 1.4.14 – Vollständige Aussagen und konsistente Zweitprüfung

[English](release-1.4.14.en.md) · [Dokumentation](README.md)

NSS 1.4.14 härtet den lokalen Lernprozess gegen verkürzte Satzteile und eine
seltene, aber gefährliche Inkonsistenz der lokalen KI ab. Ziel bleibt, einen Text
weitgehend automatisch zu prüfen, ohne aus einem richtigen Satz eine zu allgemeine
oder grammatisch unvollständige Wissenskante zu machen.

## Analyse und Re-Review

Der normale Analysebefehl bleibt unverändert:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Eine noch nicht manuell bearbeitete Prüfliste lässt sich mit den neuen Regeln
kontrollieren, ohne den Text erneut zu extrahieren:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

`recheck` erzeugt eine neue Prüfliste. Es verändert weder die Ausgangsliste noch
`knowledge.db`. Erst ein späterer, ausdrücklicher `review commit` speichert
freigegebenes Wissen.

## Einschränkungen müssen vollständig bleiben

Aus diesem Satz:

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Niederschlagsverteilung.
```

darf nicht entstehen:

```text
meeresnahe Gebirge --BEEINFLUSST--> Niederschlagsverteilung
```

Der Kandidat enthält zwar eine Einschränkung, lässt aber die Westwindzone und die
Nord-Süd-Ausrichtung weg. NSS erkennt solche fehlenden Bestandteile nun auch bei
gebeugten Wortformen und lehnt den Kandidaten technisch ab.

## Keine halben Genitivobjekte

Ein Modell kann aus einer gemeinsamen Formulierung wie `Vegetation der westlichen
und östlichen Gebirgsabdachung` versehentlich nur `östlichen Gebirgsabdachung` oder
`Vegetation der westlichen` als Ziel liefern. Beide Ausdrücke sind ohne ihren
gemeinsamen grammatischen Bezug unvollständig. NSS 1.4.14 speichert sie deshalb
nicht als eigenständige Wissensknoten.

## Richtiger Kontext bei mehrzeiligen Belegen

Bei einer eindeutigen Pronomenauflösung kann der Beleg mehrere aufeinanderfolgende
Sätze enthalten. NSS sucht dieses vollständige Wortmuster jetzt an seiner
tatsächlichen Stelle im Originaltext. Ein früher auftretender gleichnamiger Begriff
liefert dadurch nicht mehr versehentlich den falschen Kontext.

## Eng begrenzte 0,95-Freigaben

Der allgemeine Grenzwert der lokalen Zweitprüfung bleibt `0.98`. Zwei vollständig
deterministisch geprüfte Fälle dürfen bereits ab `0.95` übernommen werden:

- wörtlich und richtungsgenau belegtes `VERHINDERT`,
- ausdrückliche Entstehungsursachen der Form `X entsteht durch Y`.

Diese Ausnahmen lockern keine Beleg-, Rollen-, Richtungs- oder Modalitätsprüfung.
Eine nur vermutete Ursache wird weiterhin nicht automatisch gelernt.

## Widersprüchliche KI-Antworten

Antwortet die lokale KI zum Beispiel mit `reject`, beschreibt die Aussage in ihrer
eigenen Begründung aber als eindeutig korrekt und belegt, prüft NSS nur diesen
Kandidaten einmal erneut. Ist die zweite Antwort konsistent, wird sie normal durch
alle Freigaberegeln geführt. Bleibt sie widersprüchlich oder fällt technisch aus,
bleibt der Kandidat offen. NSS leitet keine Annahme allein aus einem positiv
klingenden Begründungstext ab.

## Ergebnis des Gebirge-Tests

Der reale Re-Review lief ohne erneute Extraktion und ohne Datenbank-Commit:

```text
Re-Review <job-id>: 0 offen / 133 gesamt
  Erneute Extraktionen: 0
  Laufzeit Re-Review: 00:00:28.777 (28.777 Sekunden)
```

Das Endergebnis:

```text
12 automatisch bestätigt
121 automatisch abgelehnt
0 offen
```

Die verkürzten Klima- und Vegetationsaussagen blieben ausgeschlossen. Zwei zuvor
unnötig offene, wörtlich belegte Aussagen konnten sicher entschieden werden. Die
Job-ID ist nur ein lokales Beispiel und fällt auf anderen Rechnern anders aus.

## Kompatibilität

- Programmversion: `1.4.14`
- Extraktionsprompt: `nss-ollama-de-v18`
- Prüfprompt: `nss-ollama-review-de-v25`
- SQLite-Schema: `1`
- Relationskatalog: unverändert
- Lern-, Review-, Antwort- und MCP-Protokolle: unverändert kompatibel
- PowerShell- und Linux-Starter: unverändert

Die vollständigen Regeln stehen in
[`architecture-1.4.md`](architecture-1.4.md), die Review-Felder in
[`api-1.0.md`](api-1.0.md) und die persistenten Tabellen in
[`database-schema.md`](database-schema.md).
