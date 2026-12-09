#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="neurofs-migration-08-") as temporary:
        database = Path(temporary) / "knowledge.db"
        with sqlite3.connect(database) as connection:
            connection.executescript(
                """
                CREATE TABLE nodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    normalized_name TEXT NOT NULL
                );
                CREATE UNIQUE INDEX idx_nodes_type_normalized_name
                    ON nodes(type, normalized_name);
                INSERT INTO nodes(type, name, normalized_name)
                    VALUES ('concept', 'Wärme', 'wärme');
                INSERT INTO nodes(type, name, normalized_name)
                    VALUES (
                        'concept',
                        CAST(X'57E4726D65' AS TEXT),
                        CAST(X'77E4726D65' AS TEXT)
                    );
                """
            )
        connection.close()

        completed = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "node",
                "resolve",
                "WÄRME",
                "--type",
                "concept",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if completed.returncode != 0:
            raise AssertionError(completed.stderr.decode("utf-8", errors="replace"))
        resolved = json.loads(completed.stdout.decode("utf-8"))
        assert len(resolved) == 2
        assert {entry["node"]["id"] for entry in resolved} == {1, 2}
        assert {entry["node"]["name"] for entry in resolved} == {"Wärme"}

        audit_process = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "node",
                "repair",
                "list",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if audit_process.returncode != 0:
            raise AssertionError(audit_process.stderr.decode("utf-8", errors="replace"))
        audit = json.loads(audit_process.stdout.decode("utf-8"))
        legacy = next(entry for entry in audit if entry["node_id"] == 2)
        assert legacy["current_name"] == "Wärme"
        assert legacy["proposed_name"] == "Wärme"
        assert legacy["encoding_issue"] == "legacy-windows-1252"
        assert legacy["action"] == "merge"
        assert legacy["merge_target_id"] == 1
        assert legacy["can_commit"] is True

        with sqlite3.connect(database) as connection:
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(nodes)").fetchall()
            }
            assert "resolution_key" in columns
            keys = connection.execute(
                "SELECT resolution_key FROM nodes ORDER BY id"
            ).fetchall()
            assert keys == [("wärme",), ("wärme",)]
            assert connection.execute(
                "SELECT COUNT(*) FROM sqlite_master "
                "WHERE type = 'table' AND name = 'node_aliases'"
            ).fetchone()[0] == 1
            assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
            assert connection.execute(
                "SELECT version, application_version FROM schema_migrations"
            ).fetchall() == [(1, "1.0"), (2, "1.4.29")]
        connection.close()

    print("NeuroFS 0.8.1 migration and legacy encoding test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
