# NeuroFS 0.9: gesteuerte assoziative Aktivierung

[English](architecture-0.9.en.md) · [Dokumentation](README.md)

Version 0.9 ergänzt den kompatiblen `recall`-Befehl um eine zweite, bewusst
steuerbare Abrufart: `activate`. Sie ist für große Wissensnetze und die Übergabe
eines kleinen, nachvollziehbaren Kontextes an eine KI gedacht.

`activate` speichert keine gefundenen Pfade als neue Aussagen. Es verändert nur
die bereits aus `recall` bekannten Zugriffsmetadaten der tatsächlich ausgegebenen
Bestpfade.

## Einfaches Beispiel

```powershell
.\scripts\neurofs.ps1 activate 1 --depth 2 --budget 100 --limit 10
```

Beispielausgabe:

```text
activation root=1 evaluated=18/100 budget_exhausted=no
2  concept  Wärme  ->ERZEUGT  family=causal  modality=asserted  score=1.520  depth=1
8  concept  Licht   ->ERZEUGT  family=causal  modality=asserted  score=1.180  depth=1
```

Die erste Zeile bedeutet: 18 Verbindungen wurden geprüft, höchstens 100 waren
erlaubt. Das Budget wurde nicht ausgeschöpft. IDs und Scores hängen vom Inhalt der
jeweiligen Datenbank ab.

## Aktivierungsbudget

Eine breite Nachbarschaft kann exponentiell viele Pfade erzeugen. 0.9 verwaltet
deshalb eine nach dem aktuellen Pfadscore sortierte Warteschlange. Starke Pfade
werden zuerst fortgesetzt. Jede semantisch zulässige, zyklusfreie Kantenprüfung
verbraucht eine Einheit aus `--budget`.

Ist das Budget aufgebraucht, liefert der Core die bis dahin besten Ergebnisse und
setzt `budget_exhausted=true`. Das ist kein Fehler, sondern ein sichtbarer Hinweis,
dass ein größeres Budget weitere Kandidaten finden könnte.

## Steuerung nach Bedeutung und Richtung

`--family causal` berücksichtigt nur Relationen aus der kausalen Familie, etwa
`VERURSACHT`, `KANN_VERURSACHEN` oder `ERZEUGT`. Andere mögliche Familien sind
beispielsweise `structural`, `spatial`, `temporal`, `function` und `safety`.

`--direction out` folgt gerichteten Kanten vom aktuellen Knoten zum Ziel.
`--direction in` sucht in Gegenrichtung nach Ausgangsknoten. `both` traversiert
beide Richtungen. Symmetrische Relationen wie `VERBUNDEN_MIT` bleiben unabhängig
von ihrer technischen Speicherrichtung erreichbar.

Beispiel: Ursachen suchen, die zu Node 2 führen:

```powershell
.\scripts\neurofs.ps1 activate 2 --family causal --direction in --depth 1
```

## Nachvollziehbarer Score

Jeder Schritt besitzt einen offen ausgegebenen Faktor:

```text
edge_factor = max(0, weight)
            * confidence
            * modality_factor
            * recency_factor

activation_score = Produkt(edge_factor) * 0.85^(Tiefe - 1)
```

`confidence` enthält bereits die aggregierte Wirkung von Unterstützung,
Widerspruch, Quellenzuverlässigkeit und Extraktionssicherheit. Dadurch erhält eine
gut belegte Kante mehr Aktivierung als eine stark widersprochene Kante.

Modalitäten werden in 0.9 so gewichtet:

| Modalität | Faktor | Bedeutung |
|---|---:|---|
| `asserted`, `necessary`, `prohibited` | 1.00 | behauptet, erforderlich oder ausdrücklich verboten |
| `probable` | 0.90 | wahrscheinlich |
| `recommended` | 0.85 | empfohlen |
| `permitted` | 0.80 | erlaubt |
| `possible` | 0.65 | möglich, aber nicht als sicher behauptet |

Deshalb bleibt `Heizung KANN_VERURSACHEN Brand` schwächer als eine ansonsten
gleich bewertete Kante `Heizung VERURSACHT Brand`.

## Aktualität

Ohne Option beträgt `recency_factor` immer `1.0`. Alte Grundlagen werden also
nicht willkürlich abgewertet. Für zeitkritische Abfragen kann eine Halbwertszeit
gesetzt werden:

```powershell
.\scripts\neurofs.ps1 activate 1 --recency-half-life-days 30
```

Dann gilt `recency_factor = 2^(-Alter_in_Tagen / 30)`. Als Alter dient der jüngste
Beleg der Kante; ohne Evidenz wird ihr Erstellungszeitpunkt verwendet. Die Option
beeinflusst nur diesen Abruf und schreibt keine neuen Gewichte in die Datenbank.

## Fragegesteuerter Kontext für KI

Die Antwortschicht erkennt wenige eindeutige Fragemuster konservativ. Beispielsweise
wird „Was verursacht Wärme?“ auf `family=causal` und `direction=in` fokussiert.
Unklare Fragen verwenden alle Familien und beide Richtungen. Explizite Optionen
haben Vorrang vor der Heuristik.

Das MCP-Werkzeug `neurofs_context` gibt ein kompaktes Paket aus:

- direkter, gespeicherter Aussage,
- getrennt markierten indirekten Assoziationspfaden,
- Quellenreferenzen und Reliability,
- verwendetem Frageprofil,
- Budgetverbrauch und Abbruchhinweis,
- den Invarianten `identity_inferred=false` und
  `indirect_paths_are_facts=false`.

Damit kann ein Sprachmodell NeuroFS als externes Gedächtnis verwenden, ohne einen
gefundenen Pfad mit einem belegten Fakt oder zwei verbundene Begriffe mit derselben
Identität zu verwechseln.

## Kompatibilität und Grenzen

- `recall` behält seine 0.2-Scoreformel und sein bisheriges Ausgabeformat.
- `activate` ist die neue 0.9-Schnittstelle; ihr JSON enthält zusätzlich alle
  Pfadfaktoren und Budgetdiagnosen.
- Pro Zielknoten wird nur der beste gefundene Pfad ausgegeben.
- Ein Knoten darf innerhalb desselben Pfades nicht wiederholt werden.
- Nur Kanten der schließlich ausgegebenen Pfade erhöhen `access_count` und
  `last_access`, jeweils höchstens einmal pro Aufruf.
- Relationsfilter und Frageheuristiken erzeugen keine neue semantische Wahrheit.
- Optionales Aktualitäts-Decaying ersetzt keine fachliche Gültigkeitsdauer von
  Aussagen; ein explizites Zeitmodell bleibt eine spätere Erweiterung.

## Praxisbeispiel: nur kausale Ursachen suchen

Angenommen, Node 7 ist `Brand`. Folgende Abfrage betrachtet nur eingehende kausale
Beziehungen und höchstens 64 zulässige Kantenprüfungen:

```powershell
.\scripts\neurofs.ps1 activate 7 --family causal --direction in `
  --depth 3 --budget 64 --limit 5
```

Beispielausgabe, gekürzt:

```text
activation root=7 evaluated=12/64 budget_exhausted=no
3  concept  Kurzschluss  ->KANN_VERURSACHEN  modality=possible  score=0.52
5  concept  Funken       ->VERURSACHT       modality=asserted  score=0.48
```

Ein niedrigerer Score von `KANN_VERURSACHEN` kann durch den Modalitätsfaktor `0.65`
entstehen. Die Ausgabe erklärt eine Suchpriorität; sie beweist nicht, dass der
Kurzschluss in einem konkreten Fall tatsächlich den Brand verursacht hat.
