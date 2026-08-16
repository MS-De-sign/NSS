# Datenbankschema

NeuroFS verwendet SQLite und aktiviert pro Verbindung die Fremdschlüsselprüfung mit
`PRAGMA foreign_keys = ON`. Das Schema wird beim Öffnen einer Datenbank idempotent
angelegt. Die ausführbare SQL-Fassung steht in [`schema.sql`](schema.sql).

## `nodes`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `id` | `INTEGER` | Primärschlüssel, automatisch vergeben | Eindeutige Node-ID |
| `type` | `TEXT` | Nicht leer, `NOT NULL` | Fachlicher Typ, z. B. `person` |
| `name` | `TEXT` | Nicht leer, `NOT NULL` | Anzeigename |
| `normalized_name` | `TEXT` | Nicht leer, zusammen mit `type` eindeutig | Getrimmter und kleingeschriebener Identitätsschlüssel |

Der zuerst gespeicherte Anzeigename bleibt unverändert erhalten. `Feuer`, ` feuer ` und `FEUER`
haben innerhalb desselben Typs denselben normalisierten Schlüssel und werden durch
`get-or-create` auf denselben Node aufgelöst. Die Kleinschreibung in 0.2 ist
ASCII-basiert; eine sprachabhängige Unicode-Normalisierung ist noch nicht enthalten.
Beim Öffnen einer 0.1-Datenbank wird `normalized_name` ergänzt und befüllt. Enthält
die alte Datenbank bereits dadurch kollidierende Nodes, wird die Migration mit einer
klaren Fehlermeldung abgebrochen, statt Nodes und Edges still zusammenzuführen.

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
| `last_access` | `TEXT` | UTC, automatisch/bei Recall aktualisiert | Letzter Zugriff im ISO-8601-Format |
| `access_count` | `INTEGER` | Nicht negativ, Standard `0` | Zahl der Recall-Zugriffe |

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
