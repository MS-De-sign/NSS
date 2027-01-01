# NeuroFS 0.6: nachvollziehbare Antworten aus dem Graphen

[English](architecture-0.6.en.md) · [Dokumentation](README.md)

NeuroFS 0.6 ergänzt eine deterministische Antwortschicht über dem bestehenden
Multi-Hop-Recall. Sie formuliert keine freien Behauptungen, sondern trennt gespeicherte
direkte Aussagen von nur während der Abfrage aktivierten indirekten Assoziationen.

```text
"Was ist Feuer?"
        |
        v
Frageform entfernen und Namen bestimmen
        |
        v
vorhandenen Node typübergreifend auflösen
        |
        v
begrenzter Multi-Hop-Recall
        |
        +---- direkte Kante ----> belegte Aussage + Provenienz
        |
        +---- mehrere Kanten ---> Assoziationspfad + Score
```

## Begriffssuche ohne Seiteneffekt

Die Antwortschicht versteht zunächst konservative deutsche Frageformen:

- `Was ist Feuer?`
- `Erkläre Feuer.`
- `Erkläre mir, was Feuer ist.`
- `Welche Beziehungen hat Feuer?`
- `Womit ist Feuer verbunden?`

Anschließend sucht sie den Anzeigenamen über alle Node-Typen. Dabei wird niemals
`get-or-create` verwendet. Ein unbekannter Begriff bleibt unbekannt und erzeugt keinen
Node. Existiert derselbe Name in mehreren Typen, liefert die Antwort `ambiguous` mit
den Kandidaten; `--node-type` kann die Auswahl festlegen.

## Direkte Aussagen

Ein Recall-Ergebnis mit Tiefe 1 verweist auf eine tatsächlich gespeicherte Kante.
Die Antwort gibt deren ursprüngliche Richtung wieder, beispielsweise:

```text
Feuer --GIBT_AB--> Wärme
```

Zu jeder angezeigten direkten Aussage werden die verfügbaren Evidenzdetails aus
`evidence explain` aufgenommen: Quelle, Fundstelle, Inhalts-Hash, Stance,
Extraktions-Confidence und Quellenzuverlässigkeit. Eine manuell angelegte Kante ohne
Evidenz bleibt sichtbar, hat aber eine leere Provenienzliste.

Seit dem vierten 1.0-Arbeitspaket werden Unterstützung und Widerspruch zusätzlich in
`support_evidence` und `contradicting_evidence` getrennt. `evidence_summary` nennt
beide Anzahlen und die Zahl unabhängiger Herkunftsgruppen. Die Textantwort zeigt die
aktuelle Edge-Confidence und weist vorhandene Widersprüche ausdrücklich aus.

## Indirekte Assoziationen

Ergebnisse ab Tiefe 2 werden nicht zu Sätzen umgedeutet. Die Ausgabe zeigt stattdessen
den traversierten Pfad in seiner tatsächlichen Kantenrichtung:

```text
Feuer --GIBT_AB→ Wärme ←DIENT_DER_ZUFUHR_VON-- Heizung
```

Damit ist sichtbar, warum `Heizung` von `Feuer` aus aktiviert wurde, ohne zu
behaupten, eine Heizung sei Feuer. Die Antwort setzt deshalb immer:

```text
identity_inferred = false
recall_persisted_as_fact = false
```

Der Association Score bleibt der 0.2-Score des besten gefundenen Pfads. Ein anderer
Pfad oder ein gemeinsamer Nachbar erzeugt keine neue Edge.

## Metadaten und Leseverhalten

Semantisch liest `ask` den Wissensgraphen. Wie der zugrunde liegende Recall
aktualisiert es jedoch `access_count` und `last_access` genau für die Kanten der
tatsächlich zurückgegebenen Bestpfade. Aus diesem Grund ist auch das MCP-Werkzeug
`neurofs_answer` technisch nicht als read-only markiert.

Die ergänzende Auflösung von Node-Namen und Pfaddetails öffnet SQLite im
Read-only-Modus. Sie verändert keine fachlichen Daten.

## Schnittstellen

Lokale CLI:

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 12 --min-score 0.05
```

MCP:

```json
{
  "name": "neurofs_answer",
  "arguments": {
    "question": "Was ist Feuer?",
    "depth": 2,
    "limit": 12,
    "min_score": 0.05
  }
}
```

Die strukturierte Antwort verwendet `neurofs-answer/1` und enthält `focus`,
`direct`, `indirect`, `answer_text`, Pfade, Scores, Confidence sowie getrennte
Unterstützung und Widersprüche. Das KI-Kontextpaket verwendet
`neurofs-context/1`. Dadurch kann ein Client die deterministische Textantwort direkt
anzeigen oder die belegten Daten später in einer eigenen Oberfläche darstellen.

## Bewusste Grenzen

- keine freie Sprachgenerierung durch ein eingebautes Modell,
- keine Antworten zu Begriffen, die nicht im Graphen vorhanden sind,
- keine automatische Wahl bei typgleichen Namenskonflikten,
- keine semantische Synonymauflösung,
- keine Persistierung indirekter Schlussfolgerungen,
- keine Garantie, dass vorhandene Quellen eine vollständige Definition enthalten.

0.6 beantwortet daher präzise, was NeuroFS zu einem Begriff gespeichert und
assoziiert hat. Es behauptet nicht, dass diese Teilmenge bereits das gesamte Wissen
über den Begriff darstellt.

## Praxisbeispiel: Fakt und Assoziation auseinanderhalten

Für den Graphen

```text
Feuer ──ERZEUGT──> Wärme <──ERZEUGT── Heizung
```

liefert

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 10
```

beispielsweise:

```text
Direkte Aussagen:
- Feuer ERZEUGT Wärme. Confidence: 0.90.

Indirekte Assoziationen:
- Heizung über Feuer → Wärme ← Heizung; Score: 0.58.
  Dieser Pfad ist kein direkter Fakt und keine Identitätsaussage.
```

In der JSON-Ausgabe steht derselbe Unterschied in getrennten Feldern:

```json
{
  "direct": [{"relation":"ERZEUGT","target":{"name":"Wärme"}}],
  "indirect": [{"target":{"name":"Heizung"},"depth":2}],
  "identity_inferred": false,
  "recall_persisted_as_fact": false
}
```
