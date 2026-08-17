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
        assert answered["status"] == "ok"
        assert answered["focus"]["name"] == "Feuer"
        assert answered["direct"][0]["statement"] == "Feuer erzeugt Wärme."
        assert answered["direct"][0]["evidence"][0]["source_locator"] == "test:feuer-artikel"
        assert any(entry["node"]["name"] == "Heizung" for entry in answered["indirect"])
        assert "keine Identitätsaussagen" in answered["answer_text"]
        assert answered["identity_inferred"] is False
        assert answered["recall_persisted_as_fact"] is False
        assert answered["context_package"]["focus"]["name"] == "Feuer"
        assert answered["context_package"]["activation"]["evaluated_edges"] >= 1
        assert answered["context_package"]["constraints"]["indirect_paths_are_facts"] is False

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

        core = str(Path(arguments.neurofs).resolve())

        def core_json(*extra: str) -> dict:
            completed = run([core, "--db", str(database), "--json", *extra])
            return json.loads(completed.stdout.decode("utf-8"))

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

    print("All NeuroFS answer tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
