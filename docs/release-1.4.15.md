# NSS 1.4.15 – Vollständige Entstehungslisten und robuste Modellantworten

[English](release-1.4.15.en.md) · [Dokumentation](README.md)

NSS 1.4.15 gewinnt korrekt belegtes Wissen zurück, das die strengen Schutzregeln
von 1.4.14 noch unnötig verworfen hatten. Die automatische Annahme bleibt
konservativ: Gelockert werden nur nachweisbare Fehlentscheidungen bei Listen,
Abschnittsgrenzen und unvollständigen Modellantworten.

## Analyse und Re-Review

Eine neue Datei wird weiterhin so geprüft:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Eine vorhandene, noch nicht manuell bearbeitete Prüfliste lässt sich ohne neue
Extraktion kontrollieren:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

`recheck` erzeugt eine neue Prüfliste. Es verändert weder die ursprüngliche Liste
noch `knowledge.db`. Erst ein ausdrücklicher `review commit` speichert Wissen.

## Entstehungslisten bleiben vollständig

Aus dieser Liste:

```text
durch reine Bruchtektonik entstehen folgende Formen:
Blockgebirge
Bruchgebirge
Schollengebirge
```

entstehen drei gerichtete Kanten:

```text
reine Bruchtektonik --VERURSACHT--> Blockgebirge
reine Bruchtektonik --VERURSACHT--> Bruchgebirge
reine Bruchtektonik --VERURSACHT--> Schollengebirge
```

Frühere Listeneinträge werden nicht mehr als vermeintlich ausgelassene
Einschränkungen des aktuellen Eintrags behandelt. Auch vollständige Ursachen in
Relativsätzen bleiben erhalten:

```text
gegeneinander drückende Lithosphärenplatten --VERURSACHT--> Gebirge
```

## Pronomen direkt hinter einer Abschnittsgrenze

Der Extraktionstext bleibt auf die eingestellte Abschnittsgröße begrenzt. Die
deterministische Belegprüfung erhält jedoch bis zu zwei vollständige Sätze vom Ende
des vorherigen Abschnitts. Damit lässt sich folgende Grenze sicher prüfen:

```text
Gebirge sind Barrieren.

Je nach ihrer Höhe und Ausdehnung haben sie großen Einfluss auf Klima und
Wettergeschehen.
```

Das Ergebnis bleibt richtungsgenau:

```text
Gebirge --BEEINFLUSST--> Klima
Gebirge --BEEINFLUSST--> Wettergeschehen
```

Der zusätzliche Kontext wird nicht selbst zur Extraktion geschickt und erzeugt
daher keine doppelten Kandidaten.

## „Steht für“ verwendet eine vorhandene Relation

`STEHT_FUER` ist kein neuer Relationsname. NSS bildet die Formulierung nach einer
festen Rollen- und Richtungsprüfung auf `STELLT_DAR` ab:

```text
Hügelland --STELLT_DAR--> Ansammlungen von Kleinerhebungen
```

Eine vertauschte Richtung wird technisch abgelehnt. Der C++-Core kanonisiert auch
manuelle Eingaben von `STEHT_FUER` und `STEHEN_FUER` zu `STELLT_DAR`.

## Tokenlimit und abgeschnittene Begründungen

Ein lokales Modell kann ein gültiges JSON-Objekt schließen, obwohl Ollama den Lauf
wegen des Tokenlimits beendet hat. NSS prüft deshalb zusätzlich `done_reason`.
Bei `length` wird die Antwort mit einem größeren Ausgabelimit wiederholt.

Endet eine Begründung erkennbar mitten im Satz, prüft NSS nur diesen Kandidaten
noch einmal separat. Bleibt die zweite Antwort unvollständig oder widersprüchlich,
wird die Aussage nicht automatisch angenommen und bleibt offen.

Gibt die Zweitprüfung einen bereits exakt geprüften Beleg nur verkürzt oder
paraphrasiert zurück, ersetzt dieser Text nicht das Original. NSS behält den
wortgetreuen Ausgangsbeleg und kennzeichnet dies in den Diagnosemetadaten.

## Ergebnis des Gebirge-Tests

Der reale Re-Review lief ohne erneute Extraktion und ohne Datenbank-Commit:

```text
Re-Review <job-id>: 0 offen / 128 gesamt
  Erneute Extraktionen: 0
  Laufzeit Re-Review: 00:00:39.591 (39.591 Sekunden)
```

Das Endergebnis:

```text
14 automatisch bestätigt
114 automatisch abgelehnt
0 offen
```

Die zuvor verlorenen Entstehungs-, Einfluss- und Entwicklungsaussagen wurden
wiedergewonnen. Der frühere `STEHT_FUER`-Vorschlag wurde korrekt als `STELLT_DAR`
eingeordnet. Die Job-ID ist nur ein lokales Beispiel.

## Kompatibilität

- Programmversion: `1.4.15`
- Extraktionsprompt: `nss-ollama-de-v19`
- Prüfprompt: `nss-ollama-review-de-v27`
- SQLite-Schema: `1`
- Relationskatalog: unverändert; zwei neue Eingabe-Aliasse für `STELLT_DAR`
- Lern-, Review-, Antwort- und MCP-Protokolle: unverändert kompatibel
- PowerShell- und Linux-Starter: unverändert

Die vollständigen Regeln stehen in
[`architecture-1.4.md`](architecture-1.4.md), die Review-Felder in
[`api-1.0.md`](api-1.0.md) und die persistenten Tabellen in
[`database-schema.md`](database-schema.md).
