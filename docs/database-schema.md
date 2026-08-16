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
Knotenpaar sind erlaubt. Die Relation wird gerichtet gespeichert. `recall` behandelt
sie für die Nachbarschaftssuche in beiden Richtungen und kennzeichnet die Richtung in
der Ausgabe.

Indizes auf `(source_node_id, weight DESC)` und `(target_node_id, weight DESC)`
beschleunigen die direkte Nachbarschaftssuche. Ein Recall aktualisiert alle betroffenen
Edges und liest sie innerhalb derselben Transaktion. Die Ausgabe wird absteigend nach
`weight`, danach nach `confidence` und Node-ID sortiert.

