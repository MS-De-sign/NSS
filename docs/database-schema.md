# NSS-Datenbankschema

Das erste, damals noch NeuroFS genannte 1.0-Arbeitspaket führte die explizite
Schema-Version `1` ein. NSS 1.3.1 ändert diese Schemaversion nicht: Analyzer und
manuelle Lernprüfung schreiben über den vorhandenen Lernvertrag in dieselben
Quellen-, Informations-, Node-, Edge- und Evidenztabellen.
SQLite speichert sie sowohl in `PRAGMA user_version` als auch nachvollziehbar in
`schema_migrations`. Bestehende NeuroFS-Datenbanken ohne Versionskennzeichnung
haben Version `0` und werden beim ersten Öffnen innerhalb einer Transaktion auf
Version `1` migriert. Schlägt ein Schritt fehl, wird die vollständige Migration
zurückgerollt. Datenbanken mit einer neueren unbekannten Version werden nicht
geöffnet oder verändert.

NeuroFS 0.9 ändert das persistente Schema nicht. Die neue Aktivierung berechnet
Budget-, Relations-, Modalitäts- und Aktualitätsfaktoren während des Abrufs und
speichert daraus keine neuen Fakten. NeuroFS 0.8.1 ergänzt die Erkennung alter Windows-1252-Bytes, die Aktualisierung
bestehender Auflösungsschlüssel und eine garantiert gültige UTF-8-JSON-Ausgabe.
NeuroFS 0.8 ergänzte aliasfähige Konzeptauflösung und kontrollierte Datenhygiene.
NeuroFS 0.7 ergänzte den Relationskatalog `relation_definitions`. Bestehende Kanten
werden dabei nicht umgeschrieben. Ingestion-Auftragsstatus liegt getrennt unter
`%LOCALAPPDATA%\NSS\ingestion` (Windows) beziehungsweise
`${XDG_DATA_HOME:-~/.local/share}/nss/ingestion` (Linux). Existiert nur der alte
NeuroFS-Pfad, wird er aus Kompatibilitätsgründen weiterverwendet. Die Auftragsdateien
enthalten keine vollständigen Rohtexte. NSS 1.3.1 verwendet versionierte
`*.review.json`-Dateien mit Kandidaten, kurzen Belegzitaten und menschlichen
Entscheidungen. Erst der abschließende Review-Commit übergibt freigegebene Claims
atomar an das Wissensschema. Die analysierten Aussagen verwenden weiterhin ausschließlich die unten beschriebenen
Quellen-, Informationsobjekt- und Evidenztabellen. Die Antwort- und
Aktivierungsschichten lesen diese Tabellen und verändern lediglich die dokumentierten
Recall-/Activation-Zugriffsmetadaten.

NSS verwendet SQLite und aktiviert pro Verbindung die Fremdschlüsselprüfung mit
`PRAGMA foreign_keys = ON`. Dateibasierte Datenbanken verwenden zusätzlich WAL,
`synchronous=NORMAL` und einen Busy-Timeout von fünf Sekunden. Das Schema wird beim
Öffnen einer Datenbank idempotent angelegt. Die ausführbare SQL-Fassung steht in
[`schema.sql`](schema.sql).

## `schema_migrations`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `version` | `INTEGER` | Primärschlüssel, größer als null | Dauerhafte Schema-Version |
| `application_version` | `TEXT` | Nicht leer | NSS-/frühere NeuroFS-Version, welche die Migration eingeführt hat |
| `applied_at` | `TEXT` | UTC-Zeitstempel | Zeitpunkt der erfolgreichen Migration |

Version `1` ist die stabile Ausgangsbasis für die weiteren 1.0-Arbeitspakete.
`PRAGMA user_version` dient der schnellen Kompatibilitätsprüfung; die Tabelle hält
die nachvollziehbare Historie. Beide Werte werden erst unmittelbar vor dem Commit
der Migration gesetzt.

Auch nach einem 1.2-Start lautet die Ausgabe daher:

```powershell
.\scripts\nss.ps1 database version
```

```text
schema_version=1 supported_schema_version=1
```

## `nodes`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `id` | `INTEGER` | Primärschlüssel, automatisch vergeben | Eindeutige Node-ID |
| `type` | `TEXT` | Nicht leer, `NOT NULL` | Fachlicher Typ, z. B. `person` |
| `name` | `TEXT` | Nicht leer, `NOT NULL` | Anzeigename |
| `normalized_name` | `TEXT` | Nicht leer, zusammen mit `type` eindeutig | Getrimmter und kleingeschriebener Identitätsschlüssel |
| `resolution_key` | `TEXT` | Nicht leer für reguläre Nodes, indiziert mit `type` | Unicode-fähiger Suchschlüssel mit vereinheitlichten Leerzeichen |

Der zuerst gespeicherte Anzeigename bleibt unverändert erhalten. `Feuer`, ` feuer ` und `FEUER`
haben innerhalb desselben Typs denselben normalisierten Schlüssel und werden durch
`get-or-create` auf denselben Node aufgelöst. Der historische `normalized_name`
bleibt aus Kompatibilitätsgründen bestehen. `resolution_key` ergänzt deutsche
Unicode-Groß-/Kleinschreibung und vereinheitlichte Zwischenräume, ohne ähnlich
klingende Begriffe gleichzusetzen.
Beim Öffnen einer 0.1-Datenbank wird `normalized_name` ergänzt und befüllt. Enthält
die alte Datenbank bereits dadurch kollidierende Nodes, wird die Migration mit einer
klaren Fehlermeldung abgebrochen, statt Nodes und Edges still zusammenzuführen.

## `node_aliases`

| Spalte | Bedeutung |
|---|---|
| `id` | Eindeutige Alias-ID |
| `node_id` | Kanonischer Zielknoten; beim Löschen des Nodes werden seine Aliasse gelöscht |
| `alias` | Erhaltener Anzeigename der Variante |
| `normalized_alias` | Unicode-fähiger Suchschlüssel |
| `kind` | Frei beschreibbare Herkunft, etwa `synonym`, `inflection`, `encoding` oder `abbreviation` |
| `created_at` | Erstellungszeitpunkt |

Ein Alias ist eine ausdrückliche Auflösungsentscheidung, keine neue Identität und
keine Wissenskante. Derselbe Alias darf absichtlich auf mehrere Nodes zeigen, damit
echte Mehrdeutigkeit sichtbar bleibt. `get-or-create` verwendet einen Alias nur,
wenn genau ein Kandidat desselben Typs existiert; andernfalls verlangt es eine
explizite Auswahl. Singular/Plural und Synonyme werden nicht heuristisch als
Identität behauptet, sondern als überprüfbare Aliasse eingetragen.

Kodierungsreparaturen speichern die alte Schreibweise als Alias. Existiert der
korrigierte Node bereits, erzeugt 0.8 zunächst nur einen Merge-Plan. Ein expliziter
Commit führt Kanten und Evidenz zusammen. Typunterschiede, entstehende Selbstkanten
und unvereinbare Evidenz desselben Informationsobjekts blockieren den Vorgang.

## `edges`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `id` | `INTEGER` | Primärschlüssel, automatisch vergeben | Eindeutige Edge-ID |
| `source_node_id` | `INTEGER` | FK auf `nodes.id`, `ON DELETE CASCADE` | Ausgangsknoten |
| `target_node_id` | `INTEGER` | FK auf `nodes.id`, `ON DELETE CASCADE` | Zielknoten |
| `relation` | `TEXT` | Nicht leer | Relationsbezeichnung |
| `weight` | `REAL` | Endliche Zahl, Standard `1.0` | Sortier-/Relevanzgewicht |
| `confidence` | `REAL` | Bereich 0 bis 1, Standard `1.0` | Vertrauen in die Relation |
| `created_at` | `TEXT` | UTC, automatisch | Erstellungszeit im ISO-8601-Format |
| `last_access` | `TEXT` | UTC, automatisch/bei Recall oder Activation aktualisiert | Letzter Zugriff im ISO-8601-Format |
| `access_count` | `INTEGER` | Nicht negativ, Standard `0` | Zahl der ausgegebenen Recall-/Activation-Zugriffe |
| `base_weight` | `REAL` | Standard `1.0` | Manuell gesetzter Prior für das Assoziationsgewicht |
| `base_confidence` | `REAL` | Bereich 0 bis 1 | Manuell gesetzter Prior für die Überzeugung |

`weight` und `confidence` sind die aktuell wirksamen Werte. Sobald Evidenz vorliegt,
werden sie deterministisch aus den unveränderten `base_*`-Werten und allen
Evidenzdatensätzen neu berechnet. Dadurch bleibt die manuelle Ausgangsaussage
erhalten und Änderungen der Quellen-Reliability können rückwirkend berechnet werden.

## `relation_definitions`

Der Relationskatalog beschreibt die Semantik bekannter Relationsnamen, ohne daraus
automatisch neue Kanten abzuleiten.

| Spalte | Bedeutung |
|---|---|
| `name` | Kanonischer Relationsname, beispielsweise `KANN_VERURSACHEN` |
| `family` | Gröbere Familie wie `causal`, `dependency` oder `structural` |
| `base_relation` | Gemeinsamer Bedeutungskern, z. B. `VERURSACHT` |
| `modality` | `asserted`, `possible`, `probable`, `necessary`, `recommended`, `prohibited` oder `permitted` |
| `polarity` | Positive oder negative Aussage |
| `directionality` | Gerichtete oder symmetrische Semantik |
| `inverse_relation` | Fachliche Gegenrichtung, sofern bekannt |
| `transitive` | Kennzeichnet fachlich transitive Relationsarten wie `UNTERART_VON` |
| `description` | Kurze menschlich lesbare Erklärung |

Damit bleiben `VERURSACHT` und `KANN_VERURSACHEN` getrennte Aussagen, gehören aber
zur selben Basisrelation. Rein grammatische Varianten werden normalisiert:
`KÖNNEN_VERURSACHEN`, `koennen verursachen` und `KANN_VERURSACHEN` ergeben alle
`KANN_VERURSACHEN`. Metadaten wie `inverse_relation` oder `transitive` dienen in 0.7
nur der Interpretation und Anzeige. Sie erzeugen keine unbelegten Fakten.

## `information_sources`

Diese Tabelle beschreibt die allgemeine Herkunft von Informationen. Der Core legt
keine Quellentypen fest; `kind` kann beispielsweise `document`, `conversation`,
`sensor`, `database`, `api`, `file` oder `website` sein.

| Spalte | Bedeutung |
|---|---|
| `kind`, `locator` | Eindeutige fachliche Identität der Quelle |
| `display_name` | Optionaler Anzeigename |
| `independence_key` | Gruppe potenziell voneinander abhängiger oder kopierter Quellen |
| `reliability` | Gewicht der Quelle zwischen 0 und 1 |

## `information_items`

Ein Informationsobjekt ist eine konkrete, versionierte Eingabe einer Quelle. Die
Kombination aus Quelle, externer Referenz und Inhaltshash ist eindeutig. Derselbe
Inhalt wird damit idempotent verarbeitet; eine geänderte Revision erhält eine neue ID.

## `edge_evidence`

| Spalte | Bedeutung |
|---|---|
| `edge_id` | Gerichtete Behauptung, auf die sich die Evidenz bezieht |
| `information_item_id` | Konkretes Informationsobjekt als Herkunft |
| `stance` | `1` unterstützt, `-1` widerspricht |
| `extraction_confidence` | Sicherheit der vorgeschalteten Analyse zwischen 0 und 1 |

Pro Informationsobjekt und Edge ist nur eine Evidenz zulässig. Ein erneuter
identischer Import ist idempotent; ein widersprüchlicher Reimport desselben Objekts
wird abgelehnt.

Der 1.0-Lernvertrag verändert dieses Schema nicht, sondern fasst seine Tabellen
transaktional zusammen: `information_sources`, `information_items`, `nodes`, `edges`
und `edge_evidence` eines Batches werden gemeinsam bestätigt oder gemeinsam
zurückgerollt. Der Änderungsbericht wird aus den Zählerständen und Edge-Werten vor
und nach der Transaktion berechnet und selbst nicht als Fachdatum gespeichert.

Selbstbezüge sind ausgeschlossen. Die Kombination aus Ausgangsknoten, Zielknoten und
Relation ist eindeutig; verschiedene Relationstypen zwischen demselben geordneten
Knotenpaar sind erlaubt. Die Relation wird gerichtet gespeichert. `recall` traversiert
sie wie in 0.1 in beiden Richtungen und kennzeichnet die jeweilige
Traversierungsrichtung in der Ausgabe.

Indizes auf `(source_node_id, weight DESC)` und `(target_node_id, weight DESC)`
beschleunigen die Nachbarschaftssuche. `recall <node-id> --depth N` besucht einfache
Pfade bis einschließlich Tiefe `N`; ein Node darf innerhalb eines Pfades nicht
wiederholt werden. Pro Ziel-Node wird nur der Pfad mit dem höchsten Association Score
zurückgegeben:

```text
score = Produkt(weight * confidence) * 0.85^(Tiefe - 1)
```

Die Ausgabe wird absteigend nach Score, bei Gleichstand nach geringerer Tiefe und
danach nach Node-ID sortiert.

Ein Recall aktualisiert `last_access` und `access_count` genau einmal für jede
eindeutige Edge, die zu mindestens einem schließlich ausgewählten Bestpfad gehört.
Edges, die während der Suche nur untersucht wurden oder ausschließlich in
unterlegenen Alternativpfaden liegen, werden nicht aktualisiert. Traversierung,
Metadaten-Update und Ergebnisaufbau laufen innerhalb derselben Transaktion.

## Temporäre Aktivierung in 0.9

`activate` verwendet dieselben `nodes`, `edges`, `relation_definitions` und
Evidenztabellen, legt aber keine zusätzliche Tabelle an. Pro geprüftem Pfadschritt
wird temporär berechnet:

```text
edge_factor = max(0, weight) * confidence * modality_factor * recency_factor
activation_score = Produkt(edge_factor) * 0.85^(Tiefe - 1)
```

`confidence` enthält bereits Unterstützung, Widerspruch, Quellen-Reliability und
Extraktionssicherheit. Der Modalitätsfaktor unterscheidet beispielsweise eine
behauptete Relation (`1.0`) von einer nur möglichen Relation (`0.65`). Der
Aktualitätsfaktor bleibt standardmäßig `1.0`; nur mit einer ausdrücklich gesetzten
Halbwertszeit wird der jüngste Beleg beziehungsweise der Erstellungszeitpunkt der
Kante berücksichtigt.

Eine Prioritätswarteschlange setzt stets den aktuell stärksten Pfad zuerst fort.
`activation_budget` begrenzt die Zahl semantisch zulässiger, zyklusfreier
Kantenprüfungen. `relation_family` und Traversierungsrichtung werden vor dem
Budgetverbrauch gefiltert. Pro Ziel-Node bleibt nur der beste innerhalb des Budgets
gefundene Pfad erhalten.

Genau wie bei `recall` werden nur eindeutige Kanten der schließlich ausgegebenen
Pfade einmal aktualisiert. Untersuchte, verworfene und wegen des Budgets nicht mehr
geprüfte Kanten bleiben unverändert. Alle Scorefaktoren, Budgetzahlen und Pfade sind
Bestandteil der Ausgabe, nicht des persistenten Schemas. Weitere Details stehen in
[`architecture-0.9.md`](architecture-0.9.md).

## Laufzeitspuren in 0.9.2

Die Visualisierung von `recall`, `activate`, `answer` und `context` erweitert das
SQLite-Schema ausdrücklich nicht. Aktuelle und letzte Aktivierung liegen begrenzt
im benachbarten Verzeichnis `activity` und enthalten ausschließlich Laufzeitdaten
wie Run-ID, Kanten-ID, Reihenfolge, Score, Tiefe und Bestpfadentscheidung. Sie sind
keine Evidenz, erzeugen keine Assoziation und dürfen nicht als Fakt ausgewertet
werden. Das Format und die Aufbewahrungsgrenzen beschreibt
[`architecture-0.9.2.md`](architecture-0.9.2.md).

## Evidenzaggregation

Evidenzbeiträge werden zunächst anhand von `independence_key` gruppiert. Innerhalb
einer Gruppe wächst der Beitrag sättigend. Dadurch wirken viele Kopien derselben
Ausgangsquelle schwächer als dieselbe Anzahl unabhängiger Quellen.

```text
effective = source.reliability * evidence.extraction_confidence
group_strength = 1 - exp(-sum(effective))
learned_association = 1 - exp(-(support_strength + contradiction_strength))
weight = base_weight + learned_association
confidence = sigmoid(logit(base_confidence) + support_strength - contradiction_strength)
```

Support erhöht die Confidence, Widerspruch senkt sie. Beide erhöhen die reine
Assoziationsstärke, da auch eine explizite Verneinung zwei Konzepte inhaltlich
miteinander verbindet. Die vollständigen Regeln und Identitätsinvarianten stehen in
[`architecture-0.3.md`](architecture-0.3.md).

## Betriebs- und Größeninformationen

Version 0.4 ergänzt einen Rückwärtsindex auf
`edge_evidence(information_item_id, edge_id)`. Er beschleunigt die Ermittlung aller
von einer Quelle betroffenen Edges, insbesondere wenn deren Reliability geändert
wird.

`database stats` liest die Tabellenanzahlen sowie `page_size`, `page_count` und
`freelist_count`. `allocated_bytes` bezeichnet reservierte SQLite-Seiten;
`reclaimable_bytes` den darin aktuell freien Anteil. `file_bytes` und `wal_bytes`
zeigen die tatsächlich vorhandenen Dateien zum Zeitpunkt der Abfrage.

`database optimize` führt `PRAGMA optimize` aus. Die optionale Variante mit
`--vacuum` checkpointet das WAL, führt `VACUUM` aus und verkleinert damit die
Hauptdatei. Es werden dabei keine Nodes, Edges, Quellen oder Evidenzen fachlich
gelöscht. Das vollständige Wachstumskonzept steht in
[`architecture-0.4.md`](architecture-0.4.md).

## Praxisbeispiel: einen kleinen Graphen in den Tabellen lesen

Für

```text
Feuer ──ERZEUGT──> Wärme <──ERZEUGT── Heizung
```

könnten die fachlich wichtigsten Zeilen vereinfacht so aussehen:

| Tabelle | Beispielzeile |
|---|---|
| `nodes` | `1, concept, Feuer, feuer` |
| `nodes` | `2, concept, Wärme, wärme` |
| `nodes` | `3, concept, Heizung, heizung` |
| `edges` | `1, source=1, target=2, ERZEUGT, weight=1.0, confidence=0.9` |
| `edges` | `2, source=3, target=2, ERZEUGT, weight=0.8, confidence=0.95` |

Eine direkte Kontrollabfrage in SQLite lautet:

```sql
SELECT e.id,
       source.name AS source,
       e.relation,
       target.name AS target,
       e.weight,
       e.confidence
FROM edges AS e
JOIN nodes AS source ON source.id = e.source_node_id
JOIN nodes AS target ON target.id = e.target_node_id
ORDER BY e.id;
```

Beispielergebnis:

```text
1|Feuer|ERZEUGT|Wärme|1.0|0.9
2|Heizung|ERZEUGT|Wärme|0.8|0.95
```

Diese Tabellenansicht zeigt auch, warum keine Identität entsteht: Es existieren drei
Node-IDs und zwei gerichtete Edges, aber keine Edge `Heizung IST Feuer`. Multi-Hop-
Ergebnisse werden zur Laufzeit berechnet und erscheinen nicht als zusätzliche Zeile.

Weitere nützliche, rein lesende Prüfungen:

```sql
PRAGMA user_version;
PRAGMA foreign_key_check;
SELECT COUNT(*) FROM nodes;
SELECT COUNT(*) FROM edges;
SELECT COUNT(*) FROM edge_evidence;
```

Für normale Administration sind die Core-Befehle `database version`,
`database check` und `database stats` vorzuziehen, weil sie das unterstützte Schema
und die Ausgabeformate kapseln.
