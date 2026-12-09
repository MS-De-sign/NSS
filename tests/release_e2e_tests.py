#!/usr/bin/env python3

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


FIXED_TEXT = (
    "Feuer benötigt Sauerstoff. "
    "Feuer erzeugt Wärme. "
    "Eine Heizung erzeugt Wärme."
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    tools = repo / "tools"
    core = Path(arguments.neurofs).resolve()

    with tempfile.TemporaryDirectory(prefix="neurofs-release-e2e-") as temporary:
        root = Path(temporary)
        database = root / "knowledge.db"
        ingestion_home = root / "ingestion"
        activity_dir = root / "activity"
        backup = root / "release-backup.db"
        environment = os.environ.copy()
        environment.update(
            {
                "NEUROFS_BIN": str(core),
                "NEUROFS_DB": str(database),
                "NEUROFS_INGEST_HOME": str(ingestion_home),
                "NEUROFS_ACTIVITY_DIR": str(activity_dir),
            }
        )

        def process(command: list[str], expected: int = 0) -> subprocess.CompletedProcess:
            completed = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
            )
            assert completed.returncode == expected, completed.stderr.decode(
                "utf-8", errors="replace"
            )
            return completed

        def ingest(*extra: str) -> dict:
            completed = process(
                [
                    sys.executable,
                    str(tools / "neurofs_ingest.py"),
                    "text",
                    FIXED_TEXT,
                    "--source-locator",
                    "release:fixed-fire-text",
                    "--source-name",
                    "NSS release fixture",
                    *extra,
                    "--json",
                ]
            )
            return json.loads(completed.stdout.decode("utf-8"))

        def core_json(*extra: str) -> dict:
            completed = process([str(core), "--db", str(database), "--json", *extra])
            return json.loads(completed.stdout.decode("utf-8"))

        preview = ingest()
        assert preview["protocol"] == "neurofs-ingest-report/1"
        assert preview["status"] == "preview"
        assert preview["proposed_claims"] == 3
        assert database.exists() is False, "release preview must not create the database"

        learned = ingest("--commit")
        assert learned["status"] == "completed"
        assert learned["stored_claims"] == 3
        assert learned["chunks"][0]["changes"]["new_nodes"] == 4
        assert learned["chunks"][0]["changes"]["new_edges"] == 3
        assert learned["chunks"][0]["changes"]["new_evidence"] == 3

        repeated = ingest("--commit", "--force")
        repeated_changes = repeated["chunks"][0]["changes"]
        assert repeated_changes["new_nodes"] == 0
        assert repeated_changes["new_edges"] == 0
        assert repeated_changes["new_evidence"] == 0
        assert repeated_changes["unchanged"] == 3

        os.environ.update(
            {
                "NEUROFS_BIN": str(core),
                "NEUROFS_DB": str(database),
                "NEUROFS_INGEST_HOME": str(ingestion_home),
                "NEUROFS_ACTIVITY_DIR": str(activity_dir),
            }
        )
        sys.path.insert(0, str(tools))
        import neurofs_mcp as bridge

        status = bridge._call_tool_impl("neurofs_status", {})
        assert status["nodes"] == 4
        assert status["edges"] == 3
        assert status["sources"] == 1
        assert status["information_items"] == 1
        assert status["evidence"] == 3

        contradiction = {
            "source_kind": "document",
            "source_locator": "release:independent-contradiction",
            "source_name": "Independent contradiction fixture",
            "independence_key": "independent-publisher-b",
            "source_reliability": 1.0,
            "external_ref": "statement-1",
            "content": "Diese Quelle widerspricht der Aussage Feuer erzeugt Wärme.",
            "claims": [
                {
                    "subject_name": "Feuer",
                    "relation": "ERZEUGT",
                    "object_name": "Wärme",
                    "stance": "contradict",
                    "extraction_confidence": 1.0,
                }
            ],
        }
        plan = bridge._call_tool_impl("neurofs_learning_plan", contradiction)
        assert plan["committed"] is False
        assert plan["changes"]["weakened"] == 1
        assert bridge._call_tool_impl("neurofs_status", {})["evidence"] == 3

        committed = bridge._call_tool_impl("neurofs_remember_batch", contradiction)
        assert committed["committed"] is True
        assert committed["changes"]["weakened"] == 1
        assert committed["claims"][0]["confidence"] < committed["claims"][0]["previous_confidence"]

        answer = bridge._call_tool(
            "neurofs_answer",
            {"question": "Was ist Feuer?", "depth": 2, "limit": 20, "min_score": 0},
        )
        assert answer["protocol"] == "neurofs-answer/1"
        assert answer["identity_inferred"] is False
        assert answer["recall_persisted_as_fact"] is False
        heat = next(entry for entry in answer["direct"] if entry["relation"] == "ERZEUGT")
        assert heat["statement"] == "Feuer erzeugt Wärme."
        assert heat["evidence_summary"] == {
            "support_count": 1,
            "contradiction_count": 1,
            "independence_groups": 2,
        }
        assert len(heat["support_evidence"]) == 1
        assert len(heat["contradicting_evidence"]) == 1
        assert any(entry["node"]["name"] == "Heizung" for entry in answer["indirect"])
        assert answer["context_package"]["constraints"]["indirect_paths_are_facts"] is False
        assert answer["context_package"]["contradictions"][0]["edge_id"] == heat["edge_id"]

        latest = json.loads((activity_dir / "latest.json").read_text(encoding="utf-8"))
        assert latest["tool"] == "neurofs_answer"
        assert latest["status"] == "complete"
        assert latest["rootNodeId"] == answer["focus"]["id"]
        assert any(event.get("kind") == "edge" for event in latest["events"])
        assert any(event.get("selected") is True for event in latest["events"])

        visualizer_spec = importlib.util.spec_from_file_location(
            "neurofs_release_visualizer", repo / "ui" / "server.py"
        )
        visualizer = importlib.util.module_from_spec(visualizer_spec)
        assert visualizer_spec.loader is not None
        visualizer_spec.loader.exec_module(visualizer)
        visual_activity = visualizer.read_activity(activity_dir)
        assert visual_activity["latest"]["runId"] == latest["runId"]
        graph = visualizer.read_graph(database)
        heat_edge = next(edge for edge in graph["edges"] if edge["id"] == heat["edge_id"])
        assert heat_edge["supportCount"] == 1
        assert heat_edge["contradictionCount"] == 1

        integrity = core_json("database", "check", "--full")
        assert integrity["ok"] is True
        backup_report = core_json("database", "backup", str(backup))
        assert backup_report["schema_version"] == 2
        assert backup.is_file()

        core_json("node", "get-or-create", "concept", "Nur nach dem Backup")
        assert bridge._call_tool_impl("neurofs_status", {})["nodes"] == 5
        restore_preview = core_json("database", "restore", str(backup))
        assert restore_preview["can_commit"] is True
        assert restore_preview["committed"] is False
        restore = core_json("database", "restore", str(backup), "--commit")
        assert restore["committed"] is True
        assert Path(restore["safety_backup_path"]).is_file()

        restored_status = bridge._call_tool_impl("neurofs_status", {})
        assert restored_status["nodes"] == 4
        assert restored_status["edges"] == 3
        assert restored_status["evidence"] == 4
        restored_answer = bridge._call_tool_impl(
            "neurofs_answer",
            {"question": "Was ist Feuer?", "depth": 2, "limit": 20, "min_score": 0},
        )
        restored_heat = next(
            entry for entry in restored_answer["direct"] if entry["relation"] == "ERZEUGT"
        )
        assert restored_heat["evidence_summary"] == heat["evidence_summary"]
        assert restored_heat["confidence"] == heat["confidence"]
        assert core_json("database", "check", "--full")["ok"] is True

        specific_water = core_json(
            "node", "get-or-create", "substance", "Testwasser"
        )
        generic_water = core_json(
            "node", "get-or-create", "concept", "Testwasser"
        )
        duplicate_groups = core_json("node", "duplicate", "list")
        water_group = next(
            group
            for group in duplicate_groups
            if group["resolution_key"] == "testwasser"
        )
        assert {node["id"] for node in water_group["nodes"]} == {
            specific_water["id"],
            generic_water["id"],
        }
        blocked_merge = core_json(
            "node", "merge", str(generic_water["id"]), str(specific_water["id"])
        )
        assert blocked_merge["cross_type"] is True
        assert blocked_merge["can_commit"] is False
        merge_preview = core_json(
            "node",
            "merge",
            str(generic_water["id"]),
            str(specific_water["id"]),
            "--allow-cross-type",
        )
        assert merge_preview["cross_type_allowed"] is True
        assert merge_preview["can_commit"] is True
        assert merge_preview["committed"] is False

        if os.name == "nt":
            umlaut_node = core_json(
                "node", "get-or-create", "concept", "Wärmekapazität"
            )
            powershell = shutil.which("powershell") or shutil.which("pwsh")
            assert powershell, "PowerShell is required for the Windows UTF-8 test"
            wrapper_environment = environment.copy()
            wrapper_environment["NSS_DB"] = str(database)
            wrapper_result = subprocess.run(
                [
                    powershell,
                    "-NoProfile",
                    "-File",
                    str(repo / "scripts" / "nss.ps1"),
                    "node",
                    "find",
                    "concept",
                    "Wärmekapazität",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=wrapper_environment,
            )
            assert wrapper_result.returncode == 0, wrapper_result.stderr.decode(
                "utf-8", errors="replace"
            )
            wrapper_output = wrapper_result.stdout.decode("utf-8")
            assert f"node {umlaut_node['id']} [concept] Wärmekapazität" in wrapper_output

    print("NSS 1.4.29 release end-to-end test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
