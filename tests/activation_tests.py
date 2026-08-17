#!/usr/bin/env python3

from __future__ import annotations

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()
    core = str(Path(arguments.neurofs).resolve())

    with tempfile.TemporaryDirectory(prefix="neurofs-activation-") as temporary:
        database = Path(temporary) / "knowledge.db"

        def run_json(*extra: str, expected: int = 0):
            completed = subprocess.run(
                [core, "--db", str(database), "--json", *extra],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if completed.returncode != expected:
                raise AssertionError(completed.stderr.decode("utf-8", errors="replace"))
            stream = completed.stdout if expected == 0 else completed.stderr
            return json.loads(stream.decode("utf-8"))

        root = run_json("node", "get-or-create", "concept", "Root")
        recent = run_json("node", "get-or-create", "concept", "Recent")
        old = run_json("node", "get-or-create", "concept", "Old")
        recent_edge = run_json(
            "link", "create", str(root["id"]), str(recent["id"]), "VERBUNDEN_MIT"
        )
        old_edge = run_json(
            "link", "create", str(root["id"]), str(old["id"]), "VERBUNDEN_MIT"
        )
        with closing(sqlite3.connect(database)) as connection:
            connection.execute(
                "UPDATE edges SET created_at = datetime('now', '-10 days') WHERE id = ?",
                (old_edge["id"],),
            )
            connection.commit()

        neutral = run_json(
            "activate",
            str(root["id"]),
            "--depth",
            "1",
            "--limit",
            "10",
            "--min-score",
            "0",
            "--budget",
            "10",
        )
        neutral_scores = {entry["name"]: entry["score"] for entry in neutral["results"]}
        assert abs(neutral_scores["Recent"] - neutral_scores["Old"]) < 1e-9

        decayed = run_json(
            "activate",
            str(root["id"]),
            "--depth",
            "1",
            "--limit",
            "10",
            "--min-score",
            "0",
            "--budget",
            "10",
            "--recency-half-life-days",
            "10",
        )
        by_name = {entry["name"]: entry for entry in decayed["results"]}
        assert by_name["Recent"]["score"] > 0.99
        assert 0.49 < by_name["Old"]["score"] < 0.51
        assert by_name["Old"]["path"][0]["age_days"] >= 9.99
        assert 0.49 < by_name["Old"]["path"][0]["recency_factor"] < 0.51
        assert decayed["budget_exhausted"] is False

        invalid = run_json(
            "activate", str(root["id"]), "--direction", "sideways", expected=1
        )
        assert "direction must be" in invalid["error"]

        with closing(sqlite3.connect(database)) as connection:
            assert connection.execute("SELECT COUNT(*) FROM nodes").fetchone()[0] == 3
            assert connection.execute("SELECT COUNT(*) FROM edges").fetchone()[0] == 2

    print("All NeuroFS 0.9 activation CLI tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
