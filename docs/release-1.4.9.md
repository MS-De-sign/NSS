# NSS 1.4.9 – Engere Belegreichweite und weniger Dubletten

[English](release-1.4.9.en.md) · [Dokumentation](README.md)

NSS 1.4.9 behebt vier Fehlerklassen aus dem echten 1.4.8-Graslauf. Die Regeln sind
allgemeine Prüfungen deutscher Satzstruktur und enthalten keine Fachwortlisten für
Gras, Wald oder Botanik.

## Listen erben keine Benennung

Bei einer Formulierung mit vorangestellter Bezeichnung gilt nur der direkt vom Verb
beschriebene Begriff:

```text
Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:
Riedgräser (Cyperaceae)
```

Die Liste nennt Familien, nicht Synonyme. Deshalb wird dieser Kandidat gesperrt:

```text
Riedgräser --WIRD_BEZEICHNET_ALS--> Sauergräser
```

Eine direkte Form bleibt gültig:

```text
Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.
Oxidationsprozesse --WIRD_BEZEICHNET_ALS--> Feuer
```

## Reflexive Änderung besitzt kein Objekt

`Das Erosionsverhalten änderte sich` ist eine intransitive Aussage. Ein Modell darf
keinen benachbarten Begriff als Objekt einer neuen Relation einsetzen. Vorschläge
wie `AENDERT_SICH` oder `AENDERT_SICH_STARK` werden daher abgelehnt. Eine explizite
Ursache oder zeitliche Folge kann weiterhin mit einer passenden vorhandenen Relation
modelliert werden, wenn der Beleg genau diese Richtung ausdrückt.

## Lesbarere Knotennamen

Ein kleingeschriebener unbestimmter Artikel, den das Modell lediglich aus dem Satz
übernommen hat, wird bei einer klaren mehrgliedrigen Nominalphrase entfernt:

```text
eine geschlossene Pflanzendecke auf dem Boden
→ geschlossene Pflanzendecke auf dem Boden
```

Die Regel ist absichtlich eng. Sie führt keine Begriffe zusammen, errät keine
Synonyme und verändert keine bereits gespeicherten Nodes.

## Rekonstruierte Dubletten aus demselben Beleg

Erzeugt das Modell für dasselbe Subjekt, dieselbe Relation und denselben Beleg einmal
ein wörtliches Objekt und einmal eine erkennbare Umschreibung, behält NSS die
wörtliche Form. Im Graslauf bleibt beispielsweise:

```text
geschlossene Pflanzendecke auf dem Boden
  --VERRINGERT--> flächenhafte Abtragung (Denudation)
```

Die zusätzlich rekonstruierte Form `Abtragung des Bodens` wird nicht als zweite
Kante übernommen. Bei einer ausdrücklichen Aufzählung wie `Feuer erzeugt Wärme und
Licht` bleiben dagegen beide unterschiedlichen Objekte erhalten.

## Gemessener Regressionseffekt

Die 38 Kandidaten des echten 1.4.8-Graslaufs wurden mit 1.4.9 erneut durch die
deterministische Abschirmung geführt, ohne Ollama erneut aufzurufen:

```text
13 automatisch prüfbare Claims
25 technisch gesperrte Kandidaten
0 offene Relationsvorschläge
```

Die alte Prüfliste und `knowledge.db` wurden dabei nicht verändert. Ein neuer
Ollama-Lauf kann andere Kandidaten formulieren und bleibt deshalb ein eigener Test.

## Neuer Testlauf

Ein bereits gestarteter Prozess verwendet bis zu seinem Ende die beim Start geladene
Version. Für einen neuen 1.4.9-Lauf gilt weiterhin:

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

Ohne `review commit` gelangt kein Kandidat in die Wissensdatenbank.

## Kompatibilität

- Programmversion: `1.4.9`
- Extraktionsprompt: `nss-ollama-de-v13`
- Prüfprompt: `nss-ollama-review-de-v17`
- SQLite-Schema: unverändert Version 1
- öffentliche Lern-, Review-, Analyzer- und MCP-Protokolle: unverändert
