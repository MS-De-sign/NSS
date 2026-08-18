#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    tools = repo / "tools"
    sys.path.insert(0, str(tools))
    import neurofs_ingest as ingestion

    chunks = ingestion.chunk_text(("A" * 150) + "\n\n" + ("B" * 150), maximum=200)
    assert len(chunks) == 2
    assert all(len(chunk) <= 200 for chunk in chunks)

    claims = ingestion.simple_analyzer(
        {"text": "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme."}
    )
    assert [(claim["subject_name"], claim["relation"], claim["object_name"]) for claim in claims] == [
        ("Feuer", "ERZEUGT", "Wärme"),
        ("Heizung", "FUEHRT_ZU", "Wärme"),
    ]

    normalized = ingestion.validate_claims(
        [
            {
                "subject_name": "Defekte Kabel",
                "relation": "KÖNNEN_VERURSACHEN",
                "object_name": "Schwelbrände",
            },
            {
                "subject_name": "Defektes Kabel",
                "relation": "VERURSACHT",
                "object_name": "Brand",
            },
        ]
    )
    assert normalized[0]["relation"] == "KANN_VERURSACHEN"
    assert normalized[0]["relation_semantics"] == {
        "name": "KANN_VERURSACHEN",
        "family": "causal",
        "base_relation": "VERURSACHT",
        "modality": "possible",
        "polarity": "positive",
        "directionality": "directed",
        "inverse_relation": "KANN_VERURSACHT_WERDEN_DURCH",
        "transitive": False,
    }
    assert normalized[1]["relation"] == "VERURSACHT"

    try:
        ingestion.validate_claims(
            [{"subject_name": "Heizung", "relation": "same_as", "object_name": "Feuer"}]
        )
    except ingestion.IngestionError as error:
        assert "explicit_identity=true" in str(error)
    else:
        raise AssertionError("implicit identity claim was accepted")

    with tempfile.TemporaryDirectory(prefix="neurofs-ingest-") as temporary:
        temporary_path = Path(temporary)
        database = temporary_path / "knowledge.db"
        state_home = temporary_path / "jobs"
        environment = os.environ.copy()
        environment["NEUROFS_BIN"] = str(Path(arguments.neurofs).resolve())
        environment["NEUROFS_DB"] = str(database)
        environment["NEUROFS_INGEST_HOME"] = str(state_home)

        def run_ingest(*extra: str) -> dict:
            completed = subprocess.run(
                [sys.executable, str(tools / "neurofs_ingest.py"), *extra, "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
            )
            if completed.returncode != 0:
                raise AssertionError(completed.stderr.decode("utf-8", errors="replace"))
            return json.loads(completed.stdout.decode("utf-8"))

        preview = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
        )
        assert preview["status"] == "preview"
        assert preview["protocol"] == "neurofs-ingest-report/1"
        assert preview["analyzer_protocol"] == "neurofs-analyzer/1"
        assert preview["proposed_claims"] == 2
        assert not database.exists(), "preview must not create the knowledge database"

        catalog_process = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "relation",
                "list",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert catalog_process.returncode == 0, catalog_process.stderr
        core_catalog = {entry["name"] for entry in json.loads(catalog_process.stdout.decode("utf-8"))}
        assert core_catalog == set(ingestion.relation_semantics.CATALOG), (
            "Python ingestion and C++ core relation catalogs must stay synchronized"
        )

        stored = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
            "--commit",
        )
        assert stored["status"] == "completed"
        assert stored["stored_claims"] == 2
        assert database.is_file()
        assert Path(stored["state_path"]).is_file()

        repeated = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
            "--commit",
        )
        assert repeated["status"] == "already_completed"

        forced = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
            "--commit",
            "--force",
        )
        assert forced["status"] == "completed"

        unicode_result = run_ingest(
            "text",
            "Zündfunke erzeugt Wärme.",
            "--source-locator",
            "test:unicode",
            "--commit",
        )
        assert unicode_result["stored_claims"] == 1

        found = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "node",
                "find",
                "concept",
                "Zündfunke",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert found.returncode == 0, found.stderr.decode("utf-8", errors="replace")
        assert json.loads(found.stdout.decode("utf-8"))["name"] == "Zündfunke"

        stats_process = subprocess.run(
            [str(Path(arguments.neurofs).resolve()), "--db", str(database), "--json", "database", "stats"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert stats_process.returncode == 0, stats_process.stderr
        stats = json.loads(stats_process.stdout.decode("utf-8"))
        assert stats["nodes"] == 4
        assert stats["edges"] == 3
        assert stats["evidence"] == 3, "forced retry must remain idempotent"

        adapter = temporary_path / "adapter.py"
        adapter.write_text(
            "import json,sys\n"
            "payload=json.load(sys.stdin)\n"
            "assert payload['protocol']=='neurofs-analyzer/1'\n"
            "json.dump({'claims':[{'subject_name':'Kerze','relation':'ERZEUGT','object_name':'Licht'}]},sys.stdout)\n",
            encoding="utf-8",
        )
        external = run_ingest(
            "text",
            "Eine Kerze erzeugt Licht.",
            "--source-locator",
            "test:article-2",
            "--analyzer",
            "command",
            "--analyzer-command",
            sys.executable,
            "--analyzer-arg",
            str(adapter),
        )
        assert external["proposed_claims"] == 1
        assert external["chunks"][0]["claims"][0]["subject_name"] == "Kerze"

        text_file = temporary_path / "wissen.txt"
        text_file.write_bytes("Holz erzeugt W\xe4rme.".encode("cp1252"))
        file_preview = run_ingest("file", str(text_file))
        assert file_preview["proposed_claims"] == 1
        assert file_preview["chunks"][0]["claims"][0]["object_name"] == "Wärme"

    print("All NeuroFS ingestion tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
