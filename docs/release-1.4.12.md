# NSS 1.4.12 – Wiederverwendbare Relationen und aktive Graph-Richtung

[English](release-1.4.12.en.md) · [Dokumentation](README.md)

NSS 1.4.12 reduziert die manuelle Nacharbeit eines großen, thematisch gemischten
Textes weiter. Im Mittelpunkt stehen stabile Relationsnamen, eindeutige
Richtungen und die Unterscheidung zwischen einem wirklich falschen Kandidaten und
einem fachlich beziehungsweise sprachlich mehrdeutigen Restfall.

## Was sich für Benutzer ändert

Der normale Analysebefehl bleibt unverändert:

```powershell
.\scripts\analyze.ps1 file .\wissen-wald.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Eine vorhandene, noch nicht manuell bearbeitete Prüfliste kann weiterhin ohne neue
Extraktion mit den verbesserten Regeln geprüft werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Beispielausgabe des in diesem Release verwendeten Wald-Re-Reviews:

```text
Re-Review <job-id>: 1 offen / 1027 gesamt
  Erneute Extraktionen: 0
  Laufzeit Re-Review: 00:02:19.053 (139.053 Sekunden)
```

Die Job-ID ist nur ein lokales Beispiel. Ein eigener Lauf erzeugt eine andere ID.
`recheck` schreibt eine neue Prüfliste, verändert aber weder die Ausgangsliste noch
die Wissensdatenbank. Erst `review commit` kann freigegebene Aussagen atomar lernen.

## Einheitliche Relationsbedeutungen

Der eingebaute Relationskatalog und der Python-Analyzer kennen nun zusätzliche
wiederverwendbare Prädikate:

- Wirkungen: `SCHAEDIGT`, `FOERDERT`, `VERDRAENGT`, `DESTABILISIERT` sowie die
  jeweiligen `KANN_*`-Varianten,
- Stoff- und Prozessbeziehungen: `BINDET`, `BEWAESSERT`,
- Lage und Nachbarschaft: `BEFINDET_SICH_AUSSERHALB_VON`, `GRENZT_AN`,
- Beschreibung und Erstellung: `GEKENNZEICHNET_DURCH`, `WIRD_ERSTELLT_MIT`,
  `WIRD_UNTERGLIEDERT_NACH`, `VEROEFFENTLICHT`,
- weitere gerichtete Bedeutungen: `HAT_VORRANG_VOR`, `WIRD_VEREHRT_IN`.

Oberflächenformen wie `BERUHT_AUF`, `ERGIBT_SICH_DURCH`, `HILFT_BEI`,
`SCHLIESST_SICH_AN` oder `LIEGT_AUSSERHALB_VON` werden auf bestehende kanonische
Bedeutungen abgebildet. Die Abbildung allein genügt nicht zur Freigabe; der konkrete
Beleg muss weiterhin Subjekt, Prädikat, Objekt, Richtung und Modalität tragen.

## Passive Sätze erhalten eine stabile Richtung

NSS speichert dieselbe fachliche Aussage nicht einmal aktiv und einmal passiv:

```text
Entnahme wird vom Menschen verursacht.
→ Mensch --VERURSACHT--> Entnahme

Kalium wird durch Tierkot zugeführt.
→ Tierkot --GIBT_AB--> Kalium

Monsunwälder werden durch Regengüsse bewässert.
→ Regengüsse --BEWAESSERT--> Monsunwälder
```

Diese Umkehr wird nur für bekannte Passivformen ausgeführt. Sie erzeugt keine
allgemeine inverse Kante und keine neue Behauptung.

## Weniger Relationsmüll

Relationsnamen sollen über viele Quellen hinweg wiederverwendbar sein. Deshalb
werden unter anderem folgende Formen technisch abgelehnt:

```text
ZERSTOERT_JAEHRLICH_WALD
ERLEBT_WANDEL_BEZUEGLICH
STIEG
VERLOR
MACHT_AUS
```

Auch eine dreistellige Bedeutung wird nicht still in eine verlustbehaftete binäre
Kante gepresst. Beispiel: Bei „Pflanze entzieht Luft Kohlendioxid“ müssen Quelle,
entnommener Stoff und Akteur unterscheidbar bleiben. Solange das Claim-Schema das
nicht ausdrücken kann, wird ein pauschales `ENTZIEHT` abgelehnt.

## Genauere Belegprüfung

Eine neue Rollenprüfung verhindert, dass das Objekt eines Ursache-Satzes im
anschließenden koordinierten Prädikat selbst zur Ursache wird. Außerdem verwendet
die Zahlenverankerung vollständige Zahlgrenzen. Damit belegt `1,24 Millionen` nicht
mehr versehentlich den Kandidaten `24 Millionen`.

Zugeschriebene Warnungen wie „Umweltschützer warnen, dass …“ benötigen weiterhin
einen erhaltenen Kontext und werden nicht als unqualifizierte Tatsache übernommen.

## Eng begrenzte automatische 0,95-Freigabe

Der globale Schwellenwert bleibt `0.98`. Nur zwei besonders klare wörtliche Muster
können nach sämtlichen deterministischen Prüfungen bereits bei `0.95` automatisch
bestätigt werden:

```text
Ein Thermometer dient zur Messung der Temperatur.
Thermometer --DIENT_ZU--> Messung der Temperatur

Sicherheit hat Vorrang vor Geschwindigkeit.
Sicherheit --HAT_VORRANG_VOR--> Geschwindigkeit
```

Die Prüfliste dokumentiert dies mit:

```json
{"threshold_override":"explicit_literal_binding"}
```

Andere Relationen erhalten diese Ausnahme nicht.

## Ergebnis des echten Waldtests

Die deterministische Vorprüfung derselben 1027 atomaren Wald-Kandidaten ergab:

```text
55 gültige Claim-Kandidaten
0 Relationsvorschläge
972 technisch gesperrte Kandidaten
```

Im anschließenden echten lokalen Re-Review mit `qwen3.5:9b` wurden 38 Aussagen
automatisch bestätigt und 988 automatisch abgelehnt. Genau ein Kandidat blieb offen:

```text
Umgang des Menschen mit dem Wald
  --WEIST_HIN_AUF-->
politisches und gesellschaftlich hoch aufgeladenes Thema der Gegenwart
```

Der Quellsatz verwendet das ungewöhnliche Verb „bezeugt“. Obwohl das Modell den
Kandidaten akzeptierte, fehlt eine sichere deterministische Freigaberegel. NSS lässt
ihn deshalb für eine menschliche Entscheidung offen. Während des Tests wurde kein
Wissen gespeichert.

## Core und Datenbank

Der C++-Core ergänzt neue und vorhandene Datenbanken idempotent um dieselben
kanonischen Relationsdefinitionen. Die Ergänzung wird nun auch unmittelbar nach
dem erstmaligen Anlegen einer leeren Datenbank ausgeführt. Das SQLite-Schema bleibt
Version `1`; vorhandene Kanten werden nicht umbenannt.

## Kompatibilität

- Programmversion: `1.4.12`
- Extraktionsprompt: `nss-ollama-de-v16`
- Prüfprompt: `nss-ollama-review-de-v20`
- SQLite-Schema: `1`
- Lern-, Review-, Antwort- und MCP-Protokolle: unverändert kompatibel
- bestehende PowerShell- und Linux-Starter: unverändert

Die vollständigen Regeln stehen in
[`architecture-1.4.md`](architecture-1.4.md), die temporären Review-Felder in
[`api-1.0.md`](api-1.0.md) und die persistenten Tabellen in
[`database-schema.md`](database-schema.md).
