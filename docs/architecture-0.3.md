# NeuroFS 0.3: Evidenzbasiertes Lernen

[English](architecture-0.3.en.md) · [Dokumentation](README.md)

## Ziel

NeuroFS 0.3 nimmt strukturierte Beobachtungen aus beliebigen Informationsquellen
entgegen. Eine Quelle kann beispielsweise ein Dokument, Gespräch, Sensor,
Dateisystemobjekt, eine Datenbank, API oder Website sein. Die Analyse des jeweiligen
Formats liegt außerhalb des Storage-Cores; sie übergibt nachvollziehbare Evidenz an
NeuroFS.

## Unverhandelbare Invarianten

1. **Identität ist keine Assoziation.** Jeder Node behält seine ID. Weder Recall noch
   Evidenzverarbeitung verschmelzen Nodes.
2. **Nähe ist keine Gleichheit.** Ein Pfad `Feuer -> Wärme -> Heizung` aktiviert
   `Heizung`, behauptet aber weder `Feuer = Heizung` noch erzeugt er eine direkte
   Faktenkante.
3. **Ein Pfad ist keine gespeicherte Tatsache.** Multi-Hop-Ergebnisse bleiben
   abgeleitete Recall-Ergebnisse und werden nicht automatisch persistiert.
4. **Relationssemantik bleibt erhalten.** `ERZEUGT`, `IST_EIN`, `ÄHNELT` und
   `WIDERSPRICHT` sind nicht austauschbar. 0.3 führt aus Pfaden keine neue Relation
   und keine Identitätsentscheidung ab.
5. **Lernen bleibt reversibel und erklärbar.** Jede Gewichtungsänderung lässt sich auf
   einzelne Informationsobjekte, Quellen und Extraktionssicherheiten zurückführen.

Die 0.2-Namensnormalisierung ist ausschließlich ein expliziter
`get-or-create`-Mechanismus. Sie ist kein lernender Merge-Algorithmus. Gleichnamige
Begriffe mit verschiedenen Bedeutungen müssen von einem vorgeschalteten Analyzer
durch unterschiedliche Typen beziehungsweise später durch Sense- oder Namespace-IDs
getrennt angelegt werden.

## Datenebenen

| Ebene | Bedeutung | 0.3-Repräsentation |
|---|---|---|
| Identität | Welches Konzept ist gemeint? | `nodes` |
| Behauptung | Welche gerichtete Relation wird behauptet? | `edges` |
| Herkunft | Woher stammt die Information? | `information_sources`, `information_items` |
| Evidenz | Unterstützt oder widerspricht ein Informationsobjekt der Behauptung? | `edge_evidence` |
| Assoziation | Wie stark sind die Konzepte durch beobachtete Informationen verbunden? | `edges.weight` |
| Überzeugung | Wie stark wird die konkrete Behauptung unterstützt? | `edges.confidence` |
| Aktivierung | Wie relevant ist ein Pfad für den aktuellen Recall? | Laufzeit-Score |

## Informationsfluss

```text
Eingabe
  -> formatspezifische Analyse
  -> Begriffsauflösung
  -> strukturierte Behauptung
  -> Evidenz mit Quelle, Informationsobjekt und Extraktionssicherheit
  -> Neuberechnung von Assoziationsgewicht und Confidence
```

Der Core analysiert in 0.3 noch keine Rohtexte, Bilder oder Webseiten. Dadurch bleibt
er klein und deterministisch. Ein Analyzer oder Agent kann beliebige Eingaben
verarbeiten und anschließend dieselbe quellenunabhängige Evidenz-API verwenden.

## Lernregel

Jede Evidenz besitzt eine Haltung (`support` oder `contradict`) und eine
Extraktionssicherheit zwischen 0 und 1. Zusätzlich besitzt die Quelle eine
Reliability zwischen 0 und 1.

Evidenzen werden nach einem `independence_key` gruppiert. Kopierte Webseiten,
Dokumentrevisionen oder voneinander abgeleitete Quellen können denselben Schlüssel
erhalten und verstärken eine Aussage dadurch nur mit abnehmendem Zusatznutzen.
Unabhängige Gruppen liefern eigenständige Beiträge.

Für jede Unabhängigkeitsgruppe werden Support und Widerspruch sättigend aggregiert:

```text
group_support    = 1 - exp(-sum(reliability * extraction_confidence))
group_contradict = 1 - exp(-sum(reliability * extraction_confidence))
```

Das gelernte Assoziationsgewicht wächst mit beiden Seiten, weil auch ein Widerspruch
zwei Konzepte semantisch miteinander in Verbindung bringt. Die Confidence der
konkreten Relation wächst mit Support und sinkt mit Widerspruch. Manuell gesetzte
`weight`- und `confidence`-Werte bleiben als Prior erhalten.

Wiederholungen erhöhen Werte nicht unbegrenzt. Einhundert Kopien derselben Quelle
werden daher nicht wie einhundert unabhängige Primärquellen behandelt. Eine
Minderheitsinformation wird nicht gelöscht, sondern bleibt als widersprechende
Evidenz erhalten.

## Abgrenzung von 0.3

0.3 stellt den lernfähigen, nachvollziehbaren Storage-Core bereit. Noch nicht
enthalten sind automatische Rohtext-/Bildextraktion, automatische Erkennung kopierter
Quellen, sprachabhängige Entity Resolution, neuronale Embeddings oder eine autonome
Bewertung der Quellenqualität.

## Praxisbeispiel: zwei Quellen, eine Aussage

Quelle A unterstützt `Feuer ERZEUGT Wärme` mit Reliability `0.9` und
Extraktionssicherheit `0.95`. Quelle B widerspricht derselben gerichteten Aussage
mit Reliability `0.7` und Extraktionssicherheit `0.8`:

```text
Quelle A ──support────> Feuer ──ERZEUGT────> Wärme
Quelle B ──contradict─> Feuer ──ERZEUGT────> Wärme
```

Eine gekürzte Erklärung der Edge sieht anschließend so aus:

```text
support=1  contradict=1  independence_groups=2
confidence=<neu aggregierter Wert>
```

NeuroFS behält beide Belege. Die Assoziation zwischen `Feuer` und `Wärme` bleibt
stark, während die Confidence der konkreten Behauptung durch den Widerspruch sinkt.
Würde Quelle B lediglich eine Kopie von A sein, müssten beide denselben
`independence_key` erhalten und würden nicht wie zwei unabhängige Bestätigungen
gezählt.
