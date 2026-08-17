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
        assert len(resolved) == 1
        assert resolved[0]["node"]["name"] == "Wärme"

        with sqlite3.connect(database) as connection:
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(nodes)").fetchall()
            }
            assert "resolution_key" in columns
            assert connection.execute(
                "SELECT resolution_key FROM nodes WHERE id = 1"
            ).fetchone()[0] == "wärme"
            assert connection.execute(
                "SELECT COUNT(*) FROM sqlite_master "
                "WHERE type = 'table' AND name = 'node_aliases'"
            ).fetchone()[0] == 1
        connection.close()

    print("NeuroFS 0.8 migration test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
