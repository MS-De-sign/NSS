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
    server = repo / "tools" / "neurofs_mcp.py"
    with tempfile.TemporaryDirectory(prefix="neurofs-mcp-") as temporary:
        environment = os.environ.copy()
        environment["NEUROFS_BIN"] = str(Path(arguments.neurofs).resolve())
        environment["NEUROFS_DB"] = str(Path(temporary) / "knowledge.db")
        activity_dir = Path(temporary) / "activity"
        environment["NEUROFS_ACTIVITY_DIR"] = str(activity_dir)
        process = subprocess.Popen(
            [sys.executable, str(server)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
        )
        assert process.stdin is not None
        assert process.stdout is not None

        next_id = 0

        def request(method: str, params: dict | None = None) -> dict:
            nonlocal next_id
            next_id += 1
            message = {"jsonrpc": "2.0", "id": next_id, "method": method}
            if params is not None:
                message["params"] = params
            process.stdin.write(
                json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                + b"\n"
            )
            process.stdin.flush()
            line = process.stdout.readline()
            if not line:
                stderr = process.stderr.read().decode("utf-8", errors="replace")
                raise AssertionError(f"MCP server exited without response: {stderr}")
            response = json.loads(line)
            assert response["id"] == next_id, response
            assert "error" not in response, response
            return response["result"]

        def call(name: str, tool_arguments: dict) -> dict:
            result = request("tools/call", {"name": name, "arguments": tool_arguments})
            assert not result.get("isError"), result
            return result["structuredContent"]

        initialized = request(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "neurofs-test", "version": "1"},
            },
        )
        assert initialized["serverInfo"] == {"name": "nss", "version": "1.4.28"}
        assert "never implicit identity" in initialized["instructions"]

        tools = request("tools/list")["tools"]
        names = {tool["name"] for tool in tools}
        assert names == {
            "neurofs_status",
            "neurofs_database_check",
            "neurofs_database_backup",
            "neurofs_relation_catalog",
            "neurofs_resolve",
            "neurofs_alias_add",
            "neurofs_hygiene_audit",
            "neurofs_remember",
            "neurofs_learning_plan",
            "neurofs_remember_batch",
            "neurofs_recall",
            "neurofs_activate",
            "neurofs_explain",
            "neurofs_answer",
            "neurofs_context",
            "neurofs_optimize",
        }

        catalog = call("neurofs_relation_catalog", {})
        possible_cause = next(
            item for item in catalog["relations"] if item["name"] == "KANN_VERURSACHEN"
        )
        assert possible_cause["family"] == "causal"
        assert possible_cause["base_relation"] == "VERURSACHT"
        assert possible_cause["modality"] == "possible"
        assert catalog["automatic_transitive_inference"] is False

        audit = call("neurofs_hygiene_audit", {})
        assert audit == {"repairs": [], "database_changed": False}

        learning_plan = call(
            "neurofs_learning_plan",
            {
                "source_kind": "document",
                "source_locator": "example-a",
                "external_ref": "sentence-1",
                "content": "Feuer erzeugt Wärme.",
                "claims": [
                    {
                        "subject_name": "Feuer",
                        "relation": "ERZEUGT",
                        "object_name": "Wärme",
                        "stance": "support",
                        "extraction_confidence": 0.9,
                    }
                ],
            },
        )
        assert learning_plan["protocol"] == "neurofs-learn-report/1"
        assert learning_plan["committed"] is False
        assert learning_plan["changes"]["new_nodes"] == 2
        empty_after_plan = call("neurofs_status", {})
        assert empty_after_plan["nodes"] == 0
        assert empty_after_plan["edges"] == 0
        assert empty_after_plan["evidence"] == 0

        fire = call(
            "neurofs_remember",
            {
                "source_kind": "document",
                "source_locator": "example-a",
                "external_ref": "sentence-1",
                "content": "Feuer erzeugt Wärme.",
                "subject_name": "Feuer",
                "relation": "ERZEUGT",
                "object_name": "Wärme",
                "stance": "support",
                "extraction_confidence": 0.9,
            },
        )
        fire_repeated = call(
            "neurofs_remember",
            {
                "source_kind": "document",
                "source_locator": "example-a",
                "external_ref": "sentence-1",
                "content": "Feuer erzeugt Wärme.",
                "subject_name": "Feuer",
                "relation": "ERZEUGT",
                "object_name": "Wärme",
                "stance": "support",
                "extraction_confidence": 0.9,
            },
        )
        heater = call(
            "neurofs_remember_batch",
            {
                "source_kind": "document",
                "source_locator": "example-b",
                "external_ref": "sentence-1",
                "content": "Eine Heizung erzeugt Wärme. Eine Kerze ist mit Feuer verbunden.",
                "claims": [
                    {
                        "subject_name": "Heizung",
                        "relation": "ERZEUGT",
                        "object_name": "Wärme",
                    },
                    {
                        "subject_name": "Kerze",
                        "relation": "VERBUNDEN_MIT",
                        "object_name": "Feuer",
                    },
                ],
            },
        )
        assert fire["identity_merged"] is False
        assert fire["protocol"] == "neurofs-learn-report/1"
        assert fire["committed"] is True
        assert fire["changes"]["new_evidence"] == 1
        assert fire_repeated["changes"]["new_evidence"] == 0
        assert fire_repeated["changes"]["unchanged"] == 1
        assert heater["claim_count"] == 2
        assert heater["changes"]["new_evidence"] == 2
        assert fire["subject"]["id"] != heater["claims"][0]["subject"]["id"]

        alias = call(
            "neurofs_alias_add",
            {
                "node_id": fire["subject"]["id"],
                "alias": "Feuerschein",
                "kind": "synonym",
            },
        )
        assert alias["alias"]["kind"] == "synonym"
        resolved = call("neurofs_resolve", {"name": "feuerschein"})
        assert resolved["candidates"][0]["node"]["id"] == fire["subject"]["id"]
        assert resolved["candidates"][0]["match_kind"] == "alias"
        assert resolved["identity_merged"] is False

        recalled_by_alias = call(
            "neurofs_recall",
            {"node_name": "FEUERSCHEIN", "depth": 1, "limit": 20},
        )
        assert recalled_by_alias["node"]["name"] == "Feuer"

        recalled = call(
            "neurofs_recall",
            {"node_name": "Feuer", "depth": 2, "limit": 20, "min_score": 0},
        )
        recalled_names = {entry["name"] for entry in recalled["results"]}
        assert {"Wärme", "Heizung"}.issubset(recalled_names), recalled

        activated = call(
            "neurofs_activate",
            {
                "node_name": "Feuer",
                "depth": 2,
                "limit": 20,
                "min_score": 0,
                "activation_budget": 20,
                "relation_family": "causal",
                "direction": "out",
            },
        )
        assert activated["node"]["name"] == "Feuer"
        assert activated["evaluated_edges"] >= 1
        assert activated["results"][0]["name"] == "Wärme"
        assert activated["results"][0]["relation_family"] == "causal"
        assert activated["results"][0]["path"][0]["modality_factor"] == 1
        activation_trace = json.loads(
            (activity_dir / "latest.json").read_text(encoding="utf-8")
        )
        assert activation_trace["tool"] == "neurofs_activate"
        assert activation_trace["status"] == "complete"
        assert activation_trace["rootNodeId"] == fire["subject"]["id"]
        assert activation_trace["summary"]["evaluatedEdges"] >= 1
        assert any(event.get("kind") == "edge" for event in activation_trace["events"])
        assert any(event.get("accepted") is True for event in activation_trace["events"])
        assert any(event.get("selected") is True for event in activation_trace["events"])
        assert len(list((activity_dir / "runs").glob("*.jsonl"))) <= 2

        answered = call(
            "neurofs_answer",
            {"question": "Was ist Feuer?", "depth": 2, "limit": 20, "min_score": 0},
        )
        assert answered["protocol"] == "neurofs-answer/1"
        assert answered["status"] == "ok"
        assert answered["focus"]["name"] == "Feuer"
        assert any(entry["node"]["name"] == "Wärme" for entry in answered["direct"])
        assert any(entry["node"]["name"] == "Heizung" for entry in answered["indirect"])
        assert answered["identity_inferred"] is False
        assert answered["activation"]["activation_budget"] == 256
        assert answered["context_package"]["constraints"]["indirect_paths_are_facts"] is False
        assert answered["context_package"]["protocol"] == "neurofs-context/1"
        assert "evidence_summary" in answered["context_package"]["direct_facts"][0]
        answer_trace = json.loads((activity_dir / "latest.json").read_text(encoding="utf-8"))
        assert answer_trace["tool"] == "neurofs_answer"
        assert answer_trace["query"] == "Was ist Feuer?"

        context = call(
            "neurofs_context",
            {
                "question": "Was verursacht Wärme?",
                "depth": 1,
                "limit": 20,
                "min_score": 0,
            },
        )
        package = context["context_package"]
        assert context["protocol"] == "neurofs-context/1"
        assert package["query_profile"] == {
            "relation_family": "causal",
            "direction": "in",
            "inferred_from_question": True,
        }
        statements = {entry["statement"] for entry in package["direct_facts"]}
        assert "Feuer erzeugt Wärme." in statements
        assert "Heizung erzeugt Wärme." in statements
        assert package["sources"]

        explained = call(
            "neurofs_explain", {"edge_id": fire["observation"]["edge_id"]}
        )
        assert explained["evidence"][0]["source_locator"] == "example-a"

        status = call("neurofs_status", {})
        assert status["schema_version"] == 1
        assert status["nodes"] == 4
        assert status["edges"] == 3
        assert status["evidence"] == 3
        database_check = call("neurofs_database_check", {"full": True})
        assert database_check["ok"] is True
        assert database_check["schema_version"] == 1
        mcp_backup_path = Path(temporary) / "mcp-backup.db"
        database_backup = call(
            "neurofs_database_backup", {"path": str(mcp_backup_path)}
        )
        assert database_backup["schema_version"] == 1
        assert mcp_backup_path.is_file()
        optimized = call("neurofs_optimize", {"vacuum": False})
        assert optimized["nodes"] == status["nodes"]

        process.stdin.close()
        return_code = process.wait(timeout=10)
        assert return_code == 0

    print("All NSS MCP tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
