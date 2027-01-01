# NSS 1.4.10 – Satzrollen und verlustfreie Aussagebedeutung

[English](release-1.4.10.en.md) · [Dokumentation](README.md)

NSS 1.4.10 härtet den lokalen Lernprozess anhand des großen Wald-Testlaufs ab.
Die Version ändert weder das Datenbankschema noch die Bedienung des Analysebefehls.
Sie verbessert die technische Entscheidung darüber, welche Modellkandidaten sicher
weiterverarbeitet werden dürfen.

## Was sich verbessert

- Begriffe müssen für eine automatische Annahme vollständig im Beleg verankert sein.
  Normale deutsche Beugungen sind erlaubt, bloß ähnliche Wortanfänge nicht.
- Alleinstehende Adjektive oder Adverbien wie `geographisch` und `unberührt` werden
  nicht als selbstständige Wissensknoten aus der Ollama-Analyse übernommen.
- `gemäß dieser Definition` kennzeichnet eine eingeschränkte Aussage. Ohne einen im
  Subjekt erhaltenen Kontext wird der Kandidat gesperrt.
- Wörter wie `kaum`, `nur wenige` und `nicht ausschließlich` dürfen nicht verloren
  gehen, wenn NSS die Einschränkung im aktuellen Schema nicht ausdrücken kann.
- `ENTHAELT`, `BESTEHT_AUS`, `ERMOEGLICHT`, passive Benennungen und relative
  Zuordnungen werden enger an ihre grammatischen Rollen gebunden.
- Ein Modalverb gilt nur für sein eigenes Prädikat. `X verursacht Y und kann Z
  schädigen` bleibt deshalb für die erste Aussage `X --VERURSACHT--> Y`.
- Häufige eindeutige Sprachformen werden auf bestehende Relationen abgebildet.
- Ungeeignete neue Relationsnamen aus Hilfsverben, Eigenschaften oder infiniten
  Passivformen werden vor der lokalen Zweitprüfung verworfen.
- Geteilte Komposita werden sicher atomisiert: Aus `Mimosen- und
  Caesalpinaceen-Arten` entstehen `Mimosen-Arten` und `Caesalpinaceen-Arten`.

## Beispiele

Diese Aussage ist wegen der verlorenen Einschränkung nicht automatisch lernbar:

```text
Lateritboden speichert kaum Nährstoffe.

Lateritboden --SPEICHERT--> Nährstoffe    gesperrt
```

Hier darf ein Name innerhalb einer Besitzphrase nicht zum Subjekt werden:

```text
Leistungen der Forstwirtschaft ermöglichen Waldwege.

Forstwirtschaft --ERMOEGLICHT--> Waldwege    gesperrt
```

Hier bleiben zwei Prädikate semantisch getrennt:

```text
Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen.

schwere Maschinen --VERURSACHT--> Bodenverdichtungen
```

Sichere Formulierungsvarianten benötigen keine neue Relationsgruppe:

```text
Waldform heißt Miombo.                    → WIRD_BEZEICHNET_ALS
Bäume wachsen in Wäldern.                 → TRITT_AUF_IN
Vegetation wird von Nadelholz dominiert.  → WIRD_GEPRAEGT_VON
Wind übt Einfluss auf Wald aus.           → BEEINFLUSST
```

## Rückprüfung des Wald-Laufs

Die vorhandene Prüfliste mit 1000 Kandidaten wurde nur gelesen und erneut durch die
deterministischen Regeln geschickt. Wegen der neu unterstützten atomaren Aufteilung
entstanden 1012 Einzelresultate:

```text
34 automatisch freigabefähige Claims
4 Claims ohne automatische Freigabe
89 offene Relationsvorschläge
885 technisch gesperrte Kandidaten
```

Weder die vorhandene Prüfliste noch `knowledge.db` wurden dabei verändert. Das ist
eine Regression der gespeicherten Modellkandidaten, kein neuer Ollama-Lauf.

## Kompatibilität

- SQLite-Schemaversion: unverändert `1`
- Extraktionsprompt: `nss-ollama-de-v14`
- lokaler Prüfprompt: `nss-ollama-review-de-v18`
- bestehende Review-, Analyzer-, Lernplan- und MCP-Protokolle: unverändert
- vorhandene Datenbanken und Prüflisten: weiterhin lesbar

Ein Re-Review einer älteren Prüfliste verwendet automatisch die aktuellen Regeln:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Der Re-Review erzeugt eine neue Prüfliste. Die ursprüngliche Liste und die
Wissensdatenbank bleiben bis zu einem ausdrücklichen `review commit` unverändert.
