#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    benchmark = repo / "tools" / "neurofs_benchmark.py"

    with tempfile.TemporaryDirectory(prefix="neurofs-benchmark-test-") as temporary:
        database = Path(temporary) / "fixture.db"

        def run(*extra: str, expected: int = 0) -> subprocess.CompletedProcess:
            completed = subprocess.run(
                [
                    sys.executable,
                    str(benchmark),
                    *extra,
                    "--database",
                    str(database),
                    "--neurofs",
                    str(Path(arguments.neurofs).resolve()),
                    "--json",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            assert completed.returncode == expected, completed.stderr.decode(
                "utf-8", errors="replace"
            )
            return completed

        created = run(
            "create",
            "--nodes",
            "1000",
            "--edges",
            "8000",
            "--runs",
            "2",
            "--budget",
            "64",
        )
        report = json.loads(created.stdout.decode("utf-8"))
        assert report["protocol"] == "neurofs-benchmark-report/1"
        assert report["storage"]["nodes"] == 1000
        assert report["storage"]["edges"] == 8000
        assert report["storage"]["schema_version"] == 1
        assert report["fixture"]["mode"] == "deterministic-direct-fixture"
        assert report["fixture"]["requested_edges"] == 8000
        assert report["recall"]["runs"] == 2
        assert report["recall"]["median_ms"] >= 0
        assert report["activation"]["evaluated_edges"] <= 64
        assert report["query_plans"]["source_neighbors"]["uses_index"] is True
        assert report["query_plans"]["target_neighbors"]["uses_index"] is True
        assert report["notes"]["fixture_build_is_production_learning"] is False

        measured = run("measure", "--runs", "2", "--budget", "32")
        measured_report = json.loads(measured.stdout.decode("utf-8"))
        assert measured_report["storage"]["nodes"] == 1000
        assert measured_report["activation"]["evaluated_edges"] <= 32

        refused = run("create", "--nodes", "10", "--edges", "20", expected=2)
        error = json.loads(refused.stderr.decode("utf-8"))
        assert "already exists" in error["error"]

        learning_database = Path(temporary) / "learning.db"
        database = learning_database
        learned = run("learn", "--claims", "100", "--batch-size", "50", "--runs", "1")
        learning_report = json.loads(learned.stdout.decode("utf-8"))
        assert learning_report["fixture"]["mode"] == "core-learn-batch"
        assert learning_report["fixture"]["requested_claims"] == 100
        assert learning_report["fixture"]["batches"] == 2
        assert learning_report["notes"]["fixture_build_is_production_learning"] is True
        assert learning_report["storage"]["nodes"] == 200
        assert learning_report["storage"]["edges"] == 100
        assert learning_report["storage"]["sources"] == 1
        assert learning_report["storage"]["information_items"] == 2
        assert learning_report["storage"]["evidence"] == 100

    print("All NeuroFS benchmark tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
