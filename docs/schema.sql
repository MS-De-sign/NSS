-- Reference schema for new databases; use the NSS core for transactional upgrades.
-- Referenzschema für neue Datenbanken. Für transaktionale Updates den NSS-Core verwenden.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(length(trim(type)) > 0),
    name TEXT NOT NULL CHECK(length(trim(name)) > 0),
    normalized_name TEXT NOT NULL CHECK(length(normalized_name) > 0),
    resolution_key TEXT NOT NULL DEFAULT ''
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_nodes_type_normalized_name
    ON nodes(type, normalized_name);
CREATE INDEX IF NOT EXISTS idx_nodes_type_resolution_key
    ON nodes(type, resolution_key);

CREATE TABLE IF NOT EXISTS node_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    alias TEXT NOT NULL CHECK(length(trim(alias)) > 0),
    normalized_alias TEXT NOT NULL CHECK(length(normalized_alias) > 0),
    kind TEXT NOT NULL CHECK(length(trim(kind)) > 0),
    created_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE(node_id, normalized_alias)
);

CREATE INDEX IF NOT EXISTS idx_node_aliases_normalized
    ON node_aliases(normalized_alias, node_id);

CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    target_node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    relation TEXT NOT NULL CHECK(length(trim(relation)) > 0),
    weight REAL NOT NULL DEFAULT 1.0,
    confidence REAL NOT NULL DEFAULT 1.0
        CHECK(confidence >= 0.0 AND confidence <= 1.0),
    created_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    last_access TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    access_count INTEGER NOT NULL DEFAULT 0 CHECK(access_count >= 0),
    base_weight REAL NOT NULL DEFAULT 1.0,
    base_confidence REAL NOT NULL DEFAULT 1.0
        CHECK(base_confidence >= 0.0 AND base_confidence <= 1.0),
    -- Normalized and validated by the core / Vom Core vereinheitlicht und geprüft
    -- count, degree, condition, frequency,
    -- subject_quantifier, object_quantifier, proportion, effect_scope.
    -- Werte und Relationsbeschränkungen siehe qualified-claims.md.
    -- See qualified-claims.en.md for allowed values and relation constraints.
    qualifiers TEXT NOT NULL DEFAULT '{}'
        CHECK(json_valid(qualifiers) AND json_type(qualifiers) = 'object'),
    CHECK(source_node_id <> target_node_id),
    UNIQUE(source_node_id, target_node_id, relation, qualifiers)
);

CREATE TABLE IF NOT EXISTS relation_definitions (
    name TEXT PRIMARY KEY CHECK(length(trim(name)) > 0),
    family TEXT NOT NULL CHECK(length(trim(family)) > 0),
    base_relation TEXT NOT NULL CHECK(length(trim(base_relation)) > 0),
    modality TEXT NOT NULL DEFAULT 'asserted'
        CHECK(modality IN ('asserted', 'possible', 'probable', 'necessary',
                           'recommended', 'prohibited', 'permitted')),
    polarity TEXT NOT NULL DEFAULT 'positive'
        CHECK(polarity IN ('positive', 'negative')),
    directionality TEXT NOT NULL DEFAULT 'directed'
        CHECK(directionality IN ('directed', 'symmetric')),
    inverse_relation TEXT NOT NULL DEFAULT '',
    transitive INTEGER NOT NULL DEFAULT 0 CHECK(transitive IN (0, 1)),
    description TEXT NOT NULL DEFAULT ''
);

-- The Core seeds the built-in 0.7 catalog idempotently. Custom catalog rows may be
-- added without changing existing edges.
-- Der Core ergänzt den eingebauten 0.7-Katalog ohne Duplikate. Eigene Einträge
-- lassen sich hinzufügen, ohne vorhandene Kanten zu verändern.

CREATE TABLE IF NOT EXISTS information_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK(length(trim(kind)) > 0),
    locator TEXT NOT NULL CHECK(length(trim(locator)) > 0),
    display_name TEXT NOT NULL DEFAULT '',
    independence_key TEXT NOT NULL CHECK(length(trim(independence_key)) > 0),
    reliability REAL NOT NULL DEFAULT 1.0
        CHECK(reliability >= 0.0 AND reliability <= 1.0),
    created_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE(kind, locator)
);

CREATE TABLE IF NOT EXISTS information_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL
        REFERENCES information_sources(id) ON DELETE CASCADE,
    external_ref TEXT NOT NULL CHECK(length(trim(external_ref)) > 0),
    content_hash TEXT NOT NULL CHECK(length(trim(content_hash)) > 0),
    observed_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE(source_id, external_ref, content_hash)
);

CREATE TABLE IF NOT EXISTS edge_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    edge_id INTEGER NOT NULL REFERENCES edges(id) ON DELETE CASCADE,
    information_item_id INTEGER NOT NULL
        REFERENCES information_items(id) ON DELETE CASCADE,
    stance INTEGER NOT NULL CHECK(stance IN (-1, 1)),
    extraction_confidence REAL NOT NULL
        CHECK(extraction_confidence >= 0.0 AND extraction_confidence <= 1.0),
    created_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE(edge_id, information_item_id)
);

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY CHECK(version > 0),
    application_version TEXT NOT NULL CHECK(length(trim(application_version)) > 0),
    applied_at TEXT NOT NULL
        DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

INSERT OR IGNORE INTO schema_migrations(version, application_version)
    VALUES (1, '1.0');

INSERT OR IGNORE INTO schema_migrations(version, application_version) VALUES (2, '1.4.29');
PRAGMA user_version = 2;

CREATE INDEX IF NOT EXISTS idx_edges_source_weight
    ON edges(source_node_id, weight DESC);
CREATE INDEX IF NOT EXISTS idx_edges_target_weight
    ON edges(target_node_id, weight DESC);
CREATE INDEX IF NOT EXISTS idx_relation_definitions_family
    ON relation_definitions(family, base_relation);
CREATE INDEX IF NOT EXISTS idx_information_items_source
    ON information_items(source_id);
CREATE INDEX IF NOT EXISTS idx_edge_evidence_edge
    ON edge_evidence(edge_id);
CREATE INDEX IF NOT EXISTS idx_edge_evidence_item_edge
    ON edge_evidence(information_item_id, edge_id);

-- Read-only examples (not run automatically)
-- Lesende Beispiele (nicht automatisch ausgeführt)
--
-- Current schema version / Aktuelle Schema-Version
--   PRAGMA user_version;
--
-- Directed claims with display names / Gerichtete Aussagen mit Anzeigenamen
--   SELECT e.id, source.name, e.relation, target.name,
--          e.weight, e.confidence, e.qualifiers
--   FROM edges AS e
--   JOIN nodes AS source ON source.id = e.source_node_id
--   JOIN nodes AS target ON target.id = e.target_node_id
--   ORDER BY e.id;
--
-- Evidence and source for an edge / Belege einer Kante einschließlich Quelle
--   SELECT ev.edge_id, ev.stance, ev.extraction_confidence,
--          src.kind, src.locator, src.reliability
--   FROM edge_evidence AS ev
--   JOIN information_items AS item ON item.id = ev.information_item_id
--   JOIN information_sources AS src ON src.id = item.source_id
--   WHERE ev.edge_id = 1;
--
-- Integrity / Integrität
--   PRAGMA foreign_key_check;
