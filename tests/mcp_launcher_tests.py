#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    parser.add_argument("--launcher", required=True)
    arguments = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="neurofs-launcher-") as temporary:
        environment = os.environ.copy()
        environment["NEUROFS_BIN"] = str(Path(arguments.neurofs).resolve())
        environment["NEUROFS_DB"] = str(Path(temporary) / "knowledge.db")
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-06-18"},
        }
        launcher = Path(arguments.launcher).resolve()
        launcher_command = (
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(launcher),
            ]
            if launcher.suffix.casefold() == ".ps1"
            else ["sh", str(launcher)]
        )
        completed = subprocess.run(
            launcher_command,
            input=json.dumps(request, separators=(",", ":")).encode("utf-8") + b"\n",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
            timeout=10,
        )
        assert completed.returncode == 0, completed.stderr.decode("utf-8", errors="replace")
        response = json.loads(completed.stdout)
        assert response["id"] == 1
        assert response["result"]["serverInfo"]["name"] == "neurofs"

    print("NeuroFS MCP launcher test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
