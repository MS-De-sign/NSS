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
    import neurofs_answer as answer

    assert answer.question_subject("Was ist Feuer?") == "Feuer"
    assert answer.question_subject("Erkläre mir, was Wärme ist!") == "Wärme"
    assert answer.question_subject("Welche Beziehungen hat Heizung?") == "Heizung"
    assert answer.question_subject("Was verursacht Wärme?") == "Wärme"
    assert answer.question_profile("Was verursacht Wärme?") == {
        "relation_family": "causal",
        "direction": "in",
        "inferred_from_question": True,
    }

    with tempfile.TemporaryDirectory(prefix="neurofs-answer-") as temporary:
        temporary_path = Path(temporary)
        database = temporary_path / "knowledge.db"
        environment = os.environ.copy()
        environment["NEUROFS_BIN"] = str(Path(arguments.neurofs).resolve())
        environment["NEUROFS_DB"] = str(database)
        environment["NEUROFS_INGEST_HOME"] = str(temporary_path / "jobs")

        def run(command: list[str], expected: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
            completed = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
            )
            if completed.returncode not in expected:
                raise AssertionError(completed.stderr.decode("utf-8", errors="replace"))
            return completed

        core = str(Path(arguments.neurofs).resolve())

        def core_json(*extra: str) -> dict:
            completed = run([core, "--db", str(database), "--json", *extra])
            return json.loads(completed.stdout.decode("utf-8"))

        run(
            [
                sys.executable,
                str(tools / "neurofs_ingest.py"),
                "text",
                "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
                "--source-locator",
                "test:feuer-artikel",
                "--commit",
                "--json",
            ]
        )

        answered_process = run(
            [
                sys.executable,
                str(tools / "neurofs_answer.py"),
                "Was ist Feuer?",
                "--depth",
                "2",
                "--limit",
                "20",
                "--min-score",
                "0",
                "--json",
            ]
        )
        answered = json.loads(answered_process.stdout.decode("utf-8"))
        assert answered["protocol"] == "neurofs-answer/1"
        assert answered["status"] == "ok"
        assert answered["focus"]["name"] == "Feuer"
        assert answered["direct"][0]["statement"] == "Feuer erzeugt Wärme."
        assert answered["direct"][0]["evidence"][0]["source_locator"] == "test:feuer-artikel"
        assert any(entry["node"]["name"] == "Heizung" for entry in answered["indirect"])
        assert "keine Identitätsaussagen" in answered["answer_text"]
        assert answered["identity_inferred"] is False
        assert answered["recall_persisted_as_fact"] is False
        assert answered["context_package"]["focus"]["name"] == "Feuer"
        assert answered["context_package"]["protocol"] == "neurofs-context/1"
        assert answered["direct"][0]["evidence_summary"] == {
            "support_count": 1,
            "contradiction_count": 0,
            "independence_groups": 1,
        }
        assert answered["context_package"]["direct_facts"][0]["confidence"] > 0.5
        assert answered["context_package"]["contradictions"] == []
        assert answered["context_package"]["activation"]["evaluated_edges"] >= 1
        assert answered["context_package"]["constraints"]["indirect_paths_are_facts"] is False

        activity_dir = temporary_path / "activity"
        latest_activity = json.loads(
            (activity_dir / "latest.json").read_text(encoding="utf-8")
        )
        current_activity = json.loads(
            (activity_dir / "current.json").read_text(encoding="utf-8")
        )
        assert latest_activity["tool"] == "neurofs_answer"
        assert latest_activity["query"] == "Was ist Feuer?"
        assert latest_activity["status"] == "complete"
        assert latest_activity["rootNodeId"] == answered["focus"]["id"]
        assert current_activity["runId"] == latest_activity["runId"]
        assert any(event.get("kind") == "edge" for event in latest_activity["events"])
        assert any(event.get("selected") is True for event in latest_activity["events"])

        fire_fact = answered["direct"][0]
        contradiction_source = core_json(
            "source",
            "get-or-create",
            "document",
            "test:independent-contradiction",
            "--independence-key",
            "publisher-b",
            "--reliability",
            "1",
        )
        contradiction_item = core_json(
            "item",
            "get-or-create",
            str(contradiction_source["id"]),
            "sentence-1",
            "sha256:contradiction",
        )
        core_json(
            "evidence",
            "observe",
            str(contradiction_item["id"]),
            str(answered["focus"]["id"]),
            str(fire_fact["node"]["id"]),
            fire_fact["relation"],
            "contradict",
            "--confidence",
            "1",
        )
        contradicted_process = run(
            [
                sys.executable,
                str(tools / "neurofs_answer.py"),
                "Was ist Feuer?",
                "--depth",
                "2",
                "--limit",
                "20",
                "--min-score",
                "0",
                "--json",
            ]
        )
        contradicted = json.loads(contradicted_process.stdout.decode("utf-8"))
        contradicted_fact = next(
            entry for entry in contradicted["direct"] if entry["edge_id"] == fire_fact["edge_id"]
        )
        assert contradicted_fact["evidence_summary"] == {
            "support_count": 1,
            "contradiction_count": 1,
            "independence_groups": 2,
        }
        assert len(contradicted_fact["support_evidence"]) == 1
        assert len(contradicted_fact["contradicting_evidence"]) == 1
        assert contradicted_fact["confidence"] < fire_fact["confidence"]
        assert "Widersprüche: 1" in contradicted["answer_text"]
        assert contradicted["context_package"]["contradictions"][0]["edge_id"] == fire_fact["edge_id"]

        causal_process = run(
            [
                sys.executable,
                str(tools / "neurofs_answer.py"),
                "Was verursacht Wärme?",
                "--depth",
                "1",
                "--min-score",
                "0",
                "--json",
            ]
        )
        causal_answer = json.loads(causal_process.stdout.decode("utf-8"))
        assert causal_answer["query_profile"]["relation_family"] == "causal"
        assert causal_answer["query_profile"]["direction"] == "in"
        assert {entry["node"]["name"] for entry in causal_answer["direct"]} == {
            "Feuer",
            "Heizung",
        }

        unknown_process = run(
            [sys.executable, str(tools / "neurofs_answer.py"), "Was ist Unbekannt?", "--json"],
            expected=(2,),
        )
        unknown = json.loads(unknown_process.stdout.decode("utf-8"))
        assert unknown["status"] == "unknown"

        fire_node = core_json("node", "find", "concept", "Feuer")
        core_json(
            "node", "alias", "add", str(fire_node["id"]), "Feuerschein", "--kind", "synonym"
        )
        alias_answer_process = run(
            [
                sys.executable,
                str(tools / "neurofs_answer.py"),
                "Was ist Feuerschein?",
                "--min-score",
                "0",
                "--json",
            ]
        )
        alias_answer = json.loads(alias_answer_process.stdout.decode("utf-8"))
        assert alias_answer["status"] == "ok"
        assert alias_answer["focus"]["id"] == fire_node["id"]

        process_node = core_json("node", "get-or-create", "process", "Verbrennung")
        oxygen = core_json("node", "get-or-create", "substance", "Sauerstoff")
        core_json("link", "create", str(process_node["id"]), str(oxygen["id"]), "BENOETIGT")
        process_answer = run(
            [
                sys.executable,
                str(tools / "neurofs_answer.py"),
                "Was ist Verbrennung?",
                "--min-score",
                "0",
                "--json",
            ]
        )
        process_result = json.loads(process_answer.stdout.decode("utf-8"))
        assert process_result["status"] == "ok"
        assert process_result["focus"]["type"] == "process"

        core_json("node", "get-or-create", "concept", "Doppelt")
        core_json("node", "get-or-create", "process", "Doppelt")
        ambiguous_process = run(
            [sys.executable, str(tools / "neurofs_answer.py"), "Was ist Doppelt?", "--json"],
            expected=(2,),
        )
        ambiguous = json.loads(ambiguous_process.stdout.decode("utf-8"))
        assert ambiguous["status"] == "ambiguous"
        assert {candidate["type"] for candidate in ambiguous["candidates"]} == {"concept", "process"}

        disambiguated_process = run(
            [
                sys.executable,
                str(tools / "neurofs_answer.py"),
                "Was ist Doppelt?",
                "--node-type",
                "process",
                "--json",
            ]
        )
        disambiguated = json.loads(disambiguated_process.stdout.decode("utf-8"))
        assert disambiguated["status"] == "ok"
        assert disambiguated["focus"]["type"] == "process"

    print("All NSS answer tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
