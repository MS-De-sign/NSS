#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile


def check_documentation(root: Path) -> None:
    docs = root / "docs"
    index = (docs / "README.md").read_text(encoding="utf-8")
    pages = {p: p.read_text(encoding="utf-8") for p in (root / "README.md", *docs.rglob("*.md"))}
    anchors = {}
    for path, body in pages.items():
        ids = set(re.findall(r'<a id="([^"]+)"', body))
        for title in re.findall(r"^#+ (.+)$", body, re.MULTILINE):
            ids.add(re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-"))
        anchors[path] = ids
        if path in (root / "README.md", docs / "README.md"):
            continue
        sibling = path.stem[:-3] + ".md" if path.name.endswith(".en.md") else path.stem + ".en.md"
        assert f"]({sibling})" in body, (path, sibling)
        assert f"]({path.relative_to(docs).as_posix()})" in index, path
    for path, body in pages.items():
        for link in re.findall(r"\[[^\]\n]*\]\(([^)\s]+)\)", body):
            if re.match(r"[a-z]+:", link):
                continue
            name, _, fragment = link.partition("#")
            target = (path.parent / name).resolve() if name else path
            assert target.is_relative_to(root) and target.is_file(), (path, link)
            if fragment:
                assert fragment in anchors[target], (path, link)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    version = (repo / "VERSION").read_text(encoding="utf-8").strip()
    check_documentation(repo)

    with tempfile.TemporaryDirectory(prefix="neurofs-package-test-") as temporary:
        root = Path(temporary)
        output = root / "dist"
        environment = os.environ.copy()
        if os.name == "nt":
            powershell = shutil.which("powershell") or shutil.which("pwsh")
            assert powershell, "PowerShell is required for the Windows package test"
            command = [
                powershell,
                "-NoProfile",
                "-File",
                str(repo / "scripts" / "package.ps1"),
                "-OutputDirectory",
                str(output),
                "-SkipBuild",
            ]
        else:
            command = [
                "sh",
                str(repo / "scripts" / "package.sh"),
                "--output",
                str(output),
                "--skip-build",
            ]
        completed = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment
        )
        assert completed.returncode == 0, completed.stderr.decode("utf-8", errors="replace")

        archives = list(output.glob("NSS-*.*"))
        archives = [path for path in archives if not path.name.endswith(".sha256")]
        archives = [path for path in archives if path.is_file()]
        assert len(archives) == 1, archives
        archive = archives[0]
        checksum_path = Path(str(archive) + ".sha256")
        assert checksum_path.is_file()
        expected_hash = checksum_path.read_text(encoding="ascii").split()[0]
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected_hash

        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as package:
                names = [name.replace("\\", "/") for name in package.namelist()]
                package.extractall(root / "extracted")
        else:
            with tarfile.open(archive, "r:gz") as package:
                members = package.getmembers()
                names = [member.name for member in members]
                assert all(
                    not Path(member.name).is_absolute() and ".." not in Path(member.name).parts
                    for member in members
                )
                package.extractall(root / "extracted")

        package_roots = {name.split("/", 1)[0] for name in names if name}
        assert len(package_roots) == 1
        package_name = next(iter(package_roots))
        assert package_name.startswith(f"NSS-{version}-")
        prefix = package_name + "/"
        required = {
            prefix + "VERSION",
            prefix + "README.md",
            prefix + "LICENSE",
            prefix + "scripts/nss.ps1",
            prefix + "scripts/nss.sh",
            prefix + "scripts/language.ps1",
            prefix + "scripts/language.sh",
            prefix + "tools/nss_language.py",
            prefix + "tools/nss_messages.py",
            prefix + "tools/nss_diagnostics.py",
            prefix + "tools/nss_relations.py",
            prefix + "scripts/neurofs.ps1",
            prefix + "scripts/neurofs.sh",
            prefix + "tools/nss_mcp.py",
            prefix + "tools/nss_ingest.py",
            prefix + "tools/neurofs_mcp.py",
            prefix + "tools/neurofs_ingest.py",
            prefix + "tools/claim_qualifiers.py",
            prefix + "tools/source_references.py",
            prefix + "ui/server.py",
            prefix + "ui/index.html",
            prefix + "docs/architecture-1.0.md",
            prefix + "docs/architecture-1.1.md",
            prefix + "docs/getting-started.md",
            prefix + "docs/getting-started.en.md",
            prefix + "docs/manual.md",
            prefix + "docs/manual.en.md",
            prefix + "docs/assets/nss-visualizer.png",
            prefix + "docs/assets/nss-visualizer.en.png",
            prefix + "docs/assets/bitcoin.svg",
            prefix + "docs/examples/network.json",
            prefix + "docs/examples/learn.txt",
        }
        if os.name == "nt":
            required.add(prefix + "build/Release/nss.exe")
        else:
            required.add(prefix + "build/nss")
        assert required.issubset(set(names)), sorted(required - set(names))

        forbidden_parts = ("/.git/", "/tests/", "/src/", "/include/", "/third_party/")
        assert not any(any(part in "/" + name for part in forbidden_parts) for name in names)
        assert not any(
            name.lower().endswith((".db", ".db-wal", ".db-shm", ".env", ".pyc"))
            for name in names
        )
        assert not any("__pycache__" in name for name in names)

        package_root = root / "extracted" / package_name
        assert (package_root / "LICENSE").read_bytes() == (repo / "LICENSE").read_bytes()
        check_documentation(package_root.resolve())
        for page in (repo / "docs").rglob("*.md"):
            assert (package_root / page.relative_to(repo)).is_file(), page
        packaged_core = (
            package_root / "build" / "Release" / "nss.exe"
            if os.name == "nt"
            else package_root / "build" / "nss"
        )
        help_result = subprocess.run(
            [str(packaged_core), "--help"], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        assert help_result.returncode == 0
        assert f"NSS - Neural Storage System {version}" in help_result.stdout.decode("utf-8")

        runtime_database = root / "runtime" / "knowledge.db"
        runtime_database.parent.mkdir()
        version_result = subprocess.run(
            [
                str(packaged_core),
                "--db",
                str(runtime_database),
                "--json",
                "database",
                "version",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert version_result.returncode == 0, version_result.stderr
        assert json.loads(version_result.stdout.decode("utf-8"))["schema_version"] == 2

        # A fresh install must reproduce the graph shown in both quick starts.
        demo = [
            str(packaged_core), "--db", str(runtime_database), "learn", "batch",
            str(package_root / "docs" / "examples" / "network.json"),
        ]
        for flags, status in [([], "preview"), (["--commit"], "committed")]:
            output = subprocess.check_output(demo + flags).decode("utf-8")
            assert f"learn batch {status}: claims=73 new_nodes=57 new_edges=73" in output
        lesson = package_root / "docs" / "examples" / "learn.txt"
        assert lesson.read_text(encoding="utf-8").strip() == "Feuer erzeugt Wärme. Feuer erzeugt Licht."

        mcp_environment = environment.copy()
        mcp_environment["NSS_BIN"] = str(packaged_core)
        mcp_environment["NSS_DB"] = str(runtime_database)
        mcp_environment["NSS_ACTIVITY_DIR"] = str(root / "activity")
        answer = subprocess.check_output(
            [sys.executable, "-X", "utf8", str(package_root / "tools" / "nss_answer.py"),
             "What is Feuer?", "--language", "english"], env=mcp_environment
        ).decode("utf-8")
        assert "Feuer produces Wärme." in answer, answer
        mcp = subprocess.Popen(
            [sys.executable, str(package_root / "tools" / "neurofs_mcp.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=mcp_environment,
        )
        assert mcp.stdin is not None and mcp.stdout is not None
        mcp.stdin.write(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18"},
                }
            ).encode("utf-8")
            + b"\n"
        )
        mcp.stdin.flush()
        response = json.loads(mcp.stdout.readline().decode("utf-8"))
        assert response["result"]["serverInfo"]["version"] == version
        mcp.stdin.close()
        assert mcp.wait(timeout=10) == 0

        assert not any(package_root.rglob("*.db"))
        assert not any(package_root.rglob("*.db-wal"))
        assert not any(package_root.rglob("*.db-shm"))

    print(f"NSS {version} package test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
