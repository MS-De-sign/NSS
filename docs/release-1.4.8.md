# NSS 1.4.8 – Gerichtete Zugehörigkeit und Kopularollen

[English](release-1.4.8.en.md) · [Dokumentation](README.md)

NSS 1.4.8 verarbeitet die fünf offenen und mehrere zu streng abgelehnte Kandidaten
des echten 1.4.7-Gras-Laufs. Die Erweiterungen sind allgemeine deutsche Satzregeln;
sie enthalten keine Sonderliste für Gras, Getreide oder Botanik.

## Eindeutige Zugehörigkeit

Die Relation `IST_ZUGEORDNET_ZU` darf automatisch bestätigt werden, wenn der Beleg
das wörtliche Muster `X gehört zu Y` besitzt und beide Seiten grammatisch stimmen:

```text
Gräser gehören zur Gruppe der Pflanzen.

Gräser --IST_ZUGEORDNET_ZU--> Gruppe der Pflanzen
```

Die Prüfung arbeitet mit einem exakten Subjekt. Deshalb wird aus `Gräser` nicht
stillschweigend `Gras`. Nachgestellte Aufzählungen können ebenso wenig das Ziel des
vorherigen Zugehörigkeitsverbs ersetzen.

## Klassen und Bezeichnungen

Universelle Klassen- und Familienformulierungen erhalten ihre speziellere
Relation:

```text
Alle Getreide sind Süßgräser.
Getreide --UNTERART_VON--> Süßgräser

Süßgräser sind eine Familie von einkeimblättrigen Pflanzen.
Süßgräser --UNTERART_VON--> einkeimblättrige Pflanzen
```

Die Benennungsform `X wird Y genannt` wird auf `WIRD_BEZEICHNET_ALS` abgebildet.
Die Richtungsprüfung aus 1.4.6 gilt auch für diese Form.

## Rollen in Kopulasätzen

`DIENT_ALS` deckt nun nicht nur `dient als` und `wird als ... verwendet` ab,
sondern auch eindeutige Funktionsrollen:

```text
Gras ist Lebensgrundlage vieler Tiere.
Gras --DIENT_ALS--> Lebensgrundlage vieler Tiere

Als Grundnahrungsmittel sind Getreidekörner eine Ernährungsgrundlage.
Getreidekörner --DIENT_ALS--> Grundnahrungsmittel
```

Für Kopulasätze verlangt NSS eine direkt verankerte Rolle. Aus späteren
Erläuterungen zusammengesetzte Objekte werden nicht automatisch gelernt.

## Modalität bei `genutzt`

Die flektierte Form `genutzt` wird nun ebenso erkannt wie `verwendet` und
`eingesetzt`. Eine Aussage wie `Heu kann als Tiereinstreu genutzt werden` ist nur
eine Möglichkeit. Weil der Katalog noch keine passende Possible-Relation für eine
Rolle enthält, wird ein behauptetes `DIENT_ALS` technisch abgelehnt.

## Gemessener Regressionseffekt

Der vollständige 1.4.7-Lauf erzeugte 38 Kandidaten mit diesem Endstand:

```text
6 automatisch bestätigt
27 automatisch abgelehnt
5 offen
```

Eine rein deterministische erneute Abschirmung derselben 38 Modellkandidaten mit
1.4.8 ergibt:

```text
15 automatisch freigabefähige Claims
23 technisch gesperrte Kandidaten
0 allein wegen der Relationsregeln offene Kandidaten
```

Die 15 Claims sind weiterhin erst Kandidaten für die lokale Zweitprüfung. Die Zahl
garantiert nicht, dass ein neuer Ollama-Lauf dieselben Formulierungen erzeugt. Die
Messung hat weder Ollama aufgerufen noch `knowledge.db` verändert.

## Neuer Testlauf

```powershell
.\scripts\analyze.ps1 file .\wissen-gras.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

Ohne `review commit` werden die automatisch bestätigten Aussagen nicht in die
Wissensdatenbank übernommen.

## Kompatibilität

- Programmversion: `1.4.8`
- Extraktionsprompt: `nss-ollama-de-v12`
- Prüfprompt: `nss-ollama-review-de-v16`
- SQLite-Schema: unverändert Version 1
- öffentliche Lern-, Review-, Analyzer- und MCP-Protokolle: unverändert
