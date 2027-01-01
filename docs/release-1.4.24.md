# NSS 1.4.24 – grammatische Rollen im Sonnenlauf

[English](release-1.4.24.en.md) · [Dokumentation](README.md)

NSS 1.4.24 folgt aus dem Vergleich des zweiten großen Sonnenlaufs mit 1.4.23.
Die Anzahl offener Kandidaten war bereits von 25 auf 19 gesunken. Zwei automatisch
angenommene Aussagen zeigten jedoch, dass Wortnähe allein nicht genügt: Ein Begriff
kann in derselben Aussage vorkommen, ohne Subjekt oder direktes Objekt der Relation
zu sein.

## `BASIERT_AUF` bindet den Satzgegenstand

```text
Die freigesetzte Energie beruht auf Kernfusion in der Proton-Proton-Reaktion.
```

Die Energie ist der grammatische Eigentümer von `beruht auf`. Die Kernfusion steht
hinter `auf` und ist dessen Komplement. NSS sperrt deshalb die unbelegte Kante:

```text
Kernfusion --BASIERT_AUF--> Proton-Proton-Reaktion
```

Eine nachfolgende Erläuterung oder Apposition ändert diese Rollen nicht.

## Streuungsmechanismus und Ort bleiben getrennt

```text
Durch Rayleigh-Streuung in der Erdatmosphäre wird Sonnenstrahlung gestreut.
```

Hier ist `Rayleigh-Streuung` der direkt mit `durch` gebundene Mechanismus. Die
`Erdatmosphäre` ist der Ort des Vorgangs. NSS akzeptiert daher:

```text
Sonnenstrahlung --WIRD_GESTREUT_DURCH--> Rayleigh-Streuung
```

Die Atmosphäre wird nicht als Streuungsmechanismus gespeichert.

## Direkte Orte statt Genitivbesitzer

Aus `nahe dem inneren Rand des Orionarms der Milchstraße` folgt eine Lage nahe dem
Rand beziehungsweise Orionarm. `Milchstraße` ist nur ein verschachtelter
Genitivbesitzer und wird nicht zu einem direkten Ziel von `BEFINDET_SICH_IN`.

## Messmethode statt Ursache

Passive Formulierungen dieser Art werden kanonisiert:

```text
Die Rotation wird über die Verschiebung von Spektrallinien bestimmt.

Rotation --WIRD_GEMESSEN_MIT--> Verschiebung von Spektrallinien
```

`WIRD_BESTIMMT_VON` wäre hier zu kausal und wird nicht verwendet.

## Sichere Untersuchungs- und Benennungsaussagen

Nach allen deterministischen Quellen-, Rollen-, Richtungs-, Modalitäts- und
Knotenprüfungen dürfen eindeutig formulierte Aussagen ab einer positiven lokalen
Prüfsicherheit von `0.95` automatisch angenommen werden:

```text
Helioseismologie --UNTERSUCHT--> Eigenschwingungen der Sonne
Absorptionslinie --WIRD_BEZEICHNET_ALS--> Fraunhoferlinie
```

Die globale Schwelle bleibt unverändert. Mehrdeutige Richtungen, unklare Anaphern,
Custom-Relationen und Widersprüche bleiben offen.

## Präzisere Review-Wiederholung

Die Konsistenzprüfung wiederholt eine Modellablehnung nur noch dann, wenn deren
Begründung die konkrete Relation tatsächlich als belegt beschreibt. Der allgemeine
Satz `the source states ...` reicht nicht mehr aus. Dadurch kann eine fachlich
richtige Ablehnung nicht versehentlich in eine Annahme umschlagen.

## Kompatibilität

- Programmversion: `1.4.24`
- Extraktionsprompt: `nss-ollama-de-v28`
- Prüfprompt: `nss-ollama-review-de-v36`
- SQLite-Schema: unverändert Version `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Bereits erzeugte Reviews werden nicht verändert. Ein Vergleich desselben Textes
mit 1.4.24 benötigt deshalb erneut `--force`.
