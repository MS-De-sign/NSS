#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()
    executable = str(Path(arguments.neurofs).resolve())

    with tempfile.TemporaryDirectory(prefix="neurofs-learn-batch-") as temporary:
        directory = Path(temporary)
        database = directory / "knowledge.db"

        def run(*command: str, expect_success: bool = True) -> dict:
            completed = subprocess.run(
                [executable, "--db", str(database), "--json", *command],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if expect_success and completed.returncode != 0:
                raise AssertionError(completed.stderr.decode("utf-8", errors="replace"))
            if not expect_success:
                assert completed.returncode != 0, "invalid batch unexpectedly succeeded"
                return json.loads(completed.stderr.decode("utf-8"))
            return json.loads(completed.stdout.decode("utf-8"))

        def write_manifest(name: str, value: dict) -> Path:
            path = directory / name
            path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
            return path

        manifest = {
            "protocol": "neurofs-learn/1",
            "source": {
                "kind": "document",
                "locator": "test:fire",
                "name": "Fire document",
                "independence_key": "publisher-a",
                "reliability": 0.9,
            },
            "item": {"external_ref": "paragraph-1", "content_hash": "sha256:fire"},
            "claims": [
                {
                    "subject_name": "Feuer",
                    "relation": "ERZEUGT",
                    "object_name": "Wärme",
                    "extraction_confidence": 0.9,
                },
                {
                    "subject_name": "Feuer",
                    "relation": "ERZEUGT",
                    "object_name": "Licht",
                    "extraction_confidence": 0.8,
                },
            ],
        }
        manifest_path = write_manifest("learn.json", manifest)

        preview = run("learn", "batch", str(manifest_path))
        assert preview["protocol"] == "neurofs-learn-report/1"
        assert preview["committed"] is False
        assert preview["changes"] == {
            "source_created": True,
            "item_created": True,
            "new_nodes": 3,
            "new_edges": 2,
            "new_evidence": 2,
            "strengthened": 0,
            "weakened": 0,
            "unchanged": 0,
        }
        empty = run("database", "stats")
        assert empty["nodes"] == empty["edges"] == empty["sources"] == 0
        assert empty["information_items"] == empty["evidence"] == 0

        committed = run("learn", "batch", str(manifest_path), "--commit")
        assert committed["committed"] is True
        assert committed["claim_count"] == 2
        assert committed["identity_merged"] is False
        assert committed["claims"][0]["observation"]["edge_id"] > 0
        assert committed["changes"]["new_nodes"] == 3

        repeated = run("learn", "batch", str(manifest_path), "--commit")
        assert repeated["changes"]["new_nodes"] == 0
        assert repeated["changes"]["new_edges"] == 0
        assert repeated["changes"]["new_evidence"] == 0
        assert repeated["changes"]["unchanged"] == 2
        stats = run("database", "stats")
        assert stats["nodes"] == 3 and stats["edges"] == 2 and stats["evidence"] == 2

        invalid = {
            "protocol": "neurofs-learn/1",
            "source": {"kind": "document", "locator": "test:invalid"},
            "item": {"external_ref": "item-1", "content_hash": "sha256:invalid"},
            "claims": [
                {"subject_name": "A", "relation": "ERZEUGT", "object_name": "B"},
                {"subject_name": "A", "relation": "ERZEUGT", "object_name": "A"},
            ],
        }
        invalid_path = write_manifest("invalid.json", invalid)
        error = run("learn", "batch", str(invalid_path), "--commit", expect_success=False)
        assert "self" in error["error"].lower()
        after_failure = run("database", "stats")
        assert after_failure["nodes"] == 3
        assert after_failure["edges"] == 2
        assert after_failure["sources"] == 1
        assert after_failure["information_items"] == 1
        assert after_failure["evidence"] == 2

        wrong_protocol = dict(manifest)
        wrong_protocol["protocol"] = "neurofs-learn/999"
        wrong_path = write_manifest("wrong-protocol.json", wrong_protocol)
        protocol_error = run("learn", "batch", str(wrong_path), expect_success=False)
        assert "protocol" in protocol_error["error"].lower()

    print("All NeuroFS learn batch tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
