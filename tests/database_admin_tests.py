#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile


def run(core: Path, *arguments: str, expect_success: bool = True) -> dict:
    completed = subprocess.run(
        [str(core), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        timeout=20,
    )
    if expect_success:
        assert completed.returncode == 0, completed.stderr
        return json.loads(completed.stdout)
    assert completed.returncode != 0, completed.stdout
    return json.loads(completed.stdout or completed.stderr)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True, type=Path)
    arguments = parser.parse_args()
    core = arguments.neurofs.resolve()

    with tempfile.TemporaryDirectory(prefix="neurofs-admin-") as temporary:
        root = Path(temporary)
        database = root / "knowledge.db"
        backup = root / "backup.db"
        prefix = ("--db", str(database), "--json")

        version = run(core, *prefix, "database", "version")
        assert version == {"schema_version": 2, "supported_schema_version": 2}

        relation_arguments = (
            "relation",
            "add",
            "BESTAEUBT",
            "--family",
            "biological",
            "--base",
            "BESTAEUBT",
            "--inverse",
            "WIRD_BESTAEUBT_VON",
            "--description",
            "Überträgt Pollen auf eine Blüte",
        )
        unconfirmed_relation = run(
            core, *prefix, *relation_arguments, expect_success=False
        )
        assert "requires explicit --commit" in unconfirmed_relation["error"]
        added_relation = run(core, *prefix, *relation_arguments, "--commit")
        assert added_relation["committed"] is True
        assert added_relation["relation"]["name"] == "BESTAEUBT"
        assert run(core, *prefix, "relation", "describe", "BESTAEUBT")[
            "family"
        ] == "biological"

        invalid_relation = run(
            core,
            *prefix,
            "relation",
            "add",
            "WURDE_ENTWICKELT_VOR_3000_JAHREN",
            "--family",
            "temporal",
            "--base",
            "ENTSTAND_IN",
            "--description",
            "Ungültiges Satzfragment",
            "--commit",
            expect_success=False,
        )
        assert "at most three semantic words" in invalid_relation["error"]

        check = run(core, *prefix, "database", "check", "--full")
        assert check["ok"] is True
        assert check["mode"] == "full"
        assert check["foreign_key_violations"] == 0

        run(core, *prefix, "node", "get-or-create", "concept", "Feuer")
        created_backup = run(core, *prefix, "database", "backup", str(backup))
        assert created_backup["path"] == str(backup)
        assert created_backup["schema_version"] == 2
        assert created_backup["file_bytes"] > 0

        duplicate = run(
            core, *prefix, "database", "backup", str(backup), expect_success=False
        )
        assert "already exists" in duplicate["error"]

        run(core, *prefix, "node", "get-or-create", "concept", "Heizung")
        preview = run(core, *prefix, "database", "restore", str(backup))
        assert preview["can_commit"] is True
        assert preview["committed"] is False
        assert preview["safety_backup_path"] is None
        assert run(core, *prefix, "database", "stats")["nodes"] == 2

        unrelated = root / "unrelated.db"
        sqlite3.connect(unrelated).close()
        rejected = run(
            core,
            *prefix,
            "database",
            "restore",
            str(unrelated),
            expect_success=False,
        )
        assert rejected["can_commit"] is False
        assert "not a supported NSS database" in rejected["reason"]

        incompatible_legacy = root / "incompatible-legacy.db"
        with sqlite3.connect(incompatible_legacy) as connection:
            connection.executescript(
                """
                CREATE TABLE nodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    name TEXT NOT NULL
                );
                CREATE TABLE edges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_node_id INTEGER NOT NULL,
                    target_node_id INTEGER NOT NULL,
                    relation TEXT NOT NULL,
                    weight REAL NOT NULL DEFAULT 1.0,
                    confidence REAL NOT NULL DEFAULT 1.0,
                    created_at TEXT NOT NULL DEFAULT '',
                    last_access TEXT NOT NULL DEFAULT '',
                    access_count INTEGER NOT NULL DEFAULT 0
                );
                INSERT INTO nodes(type, name) VALUES ('concept', 'Feuer');
                INSERT INTO nodes(type, name) VALUES ('concept', 'FEUER');
                """
            )
        connection.close()
        incompatible = run(
            core,
            *prefix,
            "database",
            "restore",
            str(incompatible_legacy),
            expect_success=False,
        )
        assert incompatible["can_commit"] is False
        assert "cannot be migrated safely" in incompatible["reason"]

        restored = run(
            core, *prefix, "database", "restore", str(backup), "--commit"
        )
        assert restored["committed"] is True
        assert restored["target_schema_version"] == 2
        assert Path(restored["safety_backup_path"]).is_file()
        assert run(core, *prefix, "database", "stats")["nodes"] == 1

    print("All NSS database administration tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
