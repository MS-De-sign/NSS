PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(length(trim(type)) > 0),
    name TEXT NOT NULL CHECK(length(trim(name)) > 0),
    normalized_name TEXT NOT NULL CHECK(length(normalized_name) > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_nodes_type_normalized_name
    ON nodes(type, normalized_name);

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
    CHECK(source_node_id <> target_node_id),
    UNIQUE(source_node_id, target_node_id, relation)
);

CREATE INDEX IF NOT EXISTS idx_edges_source_weight
    ON edges(source_node_id, weight DESC);
CREATE INDEX IF NOT EXISTS idx_edges_target_weight
    ON edges(target_node_id, weight DESC);
