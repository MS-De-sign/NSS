#!/usr/bin/env python3
"""Create isolated deterministic NSS fixtures and measure graph traversal."""

from __future__ import annotations

from nss_language import LanguageParser, diagnostic, error_text, german, localized_cli
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable


PROTOCOL = "neurofs-benchmark-report/1"
ROOT = Path(__file__).resolve().parents[1]


class BenchmarkError(RuntimeError):
    pass


def _core_path(configured: str | None) -> Path:
    if configured:
        candidate = Path(configured).expanduser().resolve()
        if candidate.is_file():
            return candidate
        raise BenchmarkError(f"NSS executable does not exist: {candidate}")
    names = ("nss.exe", "neurofs.exe") if os.name == "nt" else ("nss", "neurofs")
    candidates = tuple(
        ROOT / "build" / configuration / executable
        for executable in names
        for configuration in ("Release", "", "Debug")
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    from_path = shutil.which("nss") or shutil.which("neurofs")
    if from_path:
        return Path(from_path).resolve()
    raise BenchmarkError("NSS is not built; pass --neurofs or run the build script")


def _run_core(core: Path, database: Path, *arguments: str) -> Any:
    completed = subprocess.run(
        [str(core), "--db", str(database), "--json", *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if completed.returncode != 0:
        message = completed.stderr.decode("utf-8", errors="replace").strip()
        raise BenchmarkError(message or f"core exited with {completed.returncode}")
    try:
        return json.loads(completed.stdout.decode("utf-8"))
    except json.JSONDecodeError as error:
        raise BenchmarkError("core returned invalid JSON") from error


def _validate_fixture_size(nodes: int, edges: int) -> None:
    if nodes < 2:
        raise BenchmarkError("nodes must be at least 2")
    if edges < 1:
        raise BenchmarkError("edges must be at least 1")
    if edges > nodes * (nodes - 1):
        raise BenchmarkError("edges exceed the number of unique directed node pairs")


def _edge_rows(nodes: int, edges: int):
    for index in range(edges):
        source = index % nodes + 1
        layer = index // nodes + 1
        target = (source - 1 + layer) % nodes + 1
        weight = 1.0 - 0.02 * ((layer - 1) % 10)
        confidence = 0.95 - 0.015 * ((source + layer) % 10)
        yield (source, target, "BENCH_LINK", weight, confidence, weight, confidence)


def create_fixture(core: Path, database: Path, nodes: int, edges: int) -> dict[str, Any]:
    _validate_fixture_size(nodes, edges)
    if database.exists():
        raise BenchmarkError(
            f"benchmark database already exists: {database}; choose a new explicit path"
        )
    database.parent.mkdir(parents=True, exist_ok=True)
    _run_core(core, database, "database", "stats")

    started = time.perf_counter()
    connection = sqlite3.connect(database)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA synchronous=NORMAL")
        connection.execute("BEGIN IMMEDIATE")
        connection.executemany(
            "INSERT INTO nodes(type,name,normalized_name,resolution_key) VALUES('benchmark',?,?,?)",
            (
                (name := f"benchmark-node-{index:08d}", name, name)
                for index in range(1, nodes + 1)
            ),
        )
        connection.executemany(
            """
            INSERT INTO edges(
                source_node_id,target_node_id,relation,weight,confidence,
                base_weight,base_confidence
            ) VALUES(?,?,?,?,?,?,?)
            """,
            _edge_rows(nodes, edges),
        )
        connection.commit()
        connection.execute("ANALYZE")
        connection.commit()
        connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    elapsed = time.perf_counter() - started
    return {
        "mode": "deterministic-direct-fixture",
        "requested_nodes": nodes,
        "requested_edges": edges,
        "fixture_build_seconds": elapsed,
        "fixture_edges_per_second": edges / elapsed if elapsed else 0.0,
    }


def learn_fixture(
    core: Path, database: Path, claims: int, batch_size: int
) -> dict[str, Any]:
    if database.exists():
        raise BenchmarkError(
            f"benchmark database already exists: {database}; choose a new explicit path"
        )
    if claims < 1:
        raise BenchmarkError("claims must be at least 1")
    if batch_size < 1 or batch_size > 500:
        raise BenchmarkError("batch-size must be between 1 and 500")
    database.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    batches = 0
    with tempfile.TemporaryDirectory(prefix="neurofs-benchmark-learn-") as temporary:
        manifest_path = Path(temporary) / "manifest.json"
        for offset in range(0, claims, batch_size):
            count = min(batch_size, claims - offset)
            manifest = {
                "protocol": "neurofs-learn/1",
                "source": {
                    "kind": "benchmark",
                    "locator": "synthetic:learning-throughput",
                    "name": "Synthetic learning throughput fixture",
                    "independence_key": "synthetic-generator",
                    "reliability": 1.0,
                },
                "item": {
                    "external_ref": f"batch-{batches:06d}",
                    "content_hash": f"sha256:synthetic-{offset:012d}-{count}",
                },
                "claims": [
                    {
                        "subject_type": "benchmark",
                        "subject_name": f"learn-subject-{index:08d}",
                        "relation": "BENCH_LEARNS",
                        "object_type": "benchmark",
                        "object_name": f"learn-object-{index:08d}",
                        "stance": "support",
                        "extraction_confidence": 1.0,
                    }
                    for index in range(offset + 1, offset + count + 1)
                ],
            }
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
            report = _run_core(
                core, database, "learn", "batch", str(manifest_path), "--commit"
            )
            if report.get("changes", {}).get("new_evidence") != count:
                raise BenchmarkError("learning fixture did not store the expected evidence")
            batches += 1
    elapsed = time.perf_counter() - started
    return {
        "mode": "core-learn-batch",
        "requested_claims": claims,
        "batch_size": batch_size,
        "batches": batches,
        "learning_seconds": elapsed,
        "claims_per_second": claims / elapsed if elapsed else 0.0,
    }


def _timings(operation: Callable[[], Any], runs: int) -> dict[str, Any]:
    operation()
    samples: list[float] = []
    last_result: Any = None
    for _ in range(runs):
        started = time.perf_counter()
        last_result = operation()
        samples.append((time.perf_counter() - started) * 1000.0)
    ordered = sorted(samples)
    p95_index = max(0, math.ceil(len(ordered) * 0.95) - 1)
    if isinstance(last_result, dict):
        result_count = len(last_result.get("results", []))
    elif isinstance(last_result, list):
        result_count = len(last_result)
    else:
        result_count = None
    return {
        "runs": runs,
        "median_ms": statistics.median(samples),
        "p95_ms": ordered[p95_index],
        "minimum_ms": ordered[0],
        "maximum_ms": ordered[-1],
        "last_result_count": result_count,
        "last_result": last_result,
    }


def _query_plans(database: Path) -> dict[str, Any]:
    connection = sqlite3.connect(f"file:{database.as_posix()}?mode=ro", uri=True)
    try:
        source = connection.execute(
            "EXPLAIN QUERY PLAN SELECT * FROM edges WHERE source_node_id=? ORDER BY weight DESC LIMIT 20",
            (1,),
        ).fetchall()
        target = connection.execute(
            "EXPLAIN QUERY PLAN SELECT * FROM edges WHERE target_node_id=? ORDER BY weight DESC LIMIT 20",
            (1,),
        ).fetchall()
    finally:
        connection.close()

    def view(rows: list[tuple[Any, ...]]) -> dict[str, Any]:
        details = [str(row[3]) for row in rows]
        return {
            "details": details,
            "uses_index": any("USING INDEX" in detail.upper() for detail in details),
        }

    return {"source_neighbors": view(source), "target_neighbors": view(target)}


def measure(
    core: Path,
    database: Path,
    *,
    root_node: int,
    depth: int,
    limit: int,
    budget: int,
    runs: int,
) -> dict[str, Any]:
    if not database.is_file():
        raise BenchmarkError(f"benchmark database does not exist: {database}")
    if runs < 1 or runs > 100:
        raise BenchmarkError("runs must be between 1 and 100")
    if depth < 1 or depth > 8:
        raise BenchmarkError("depth must be between 1 and 8")
    if limit < 1 or limit > 100:
        raise BenchmarkError("limit must be between 1 and 100")
    if budget < 1 or budget > 100000:
        raise BenchmarkError("budget must be between 1 and 100000")

    recall = _timings(
        lambda: _run_core(
            core,
            database,
            "recall",
            str(root_node),
            "--depth",
            str(depth),
            "--limit",
            str(limit),
            "--min-score",
            "0",
        ),
        runs,
    )
    activation = _timings(
        lambda: _run_core(
            core,
            database,
            "activate",
            str(root_node),
            "--depth",
            str(depth),
            "--limit",
            str(limit),
            "--min-score",
            "0",
            "--budget",
            str(budget),
        ),
        runs,
    )
    activation_result = activation.pop("last_result")
    recall.pop("last_result")
    return {
        "protocol": PROTOCOL,
        "database": str(database),
        "root_node": root_node,
        "parameters": {
            "depth": depth,
            "limit": limit,
            "activation_budget": budget,
        },
        "storage": _run_core(core, database, "database", "stats"),
        "recall": recall,
        "activation": {
            **activation,
            "evaluated_edges": int(activation_result["evaluated_edges"]),
            "budget_exhausted": bool(activation_result["budget_exhausted"]),
        },
        "query_plans": _query_plans(database),
        "notes": {
            "fixture_build_is_production_learning": False,
            "access_metadata_is_updated_by_measurements": True,
            "indirect_paths_are_persisted": False,
        },
    }


def _write_report(report: dict[str, Any], json_output: bool) -> None:
    if json_output:
        sys.stdout.buffer.write(
            json.dumps(report, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            + b"\n"
        )
        return
    storage = report["storage"]
    if german():
        print(f"Knoten={storage['nodes']} Kanten={storage['edges']} Datenbank_Bytes={storage['total_bytes']}")
        print(f"Abruf Median={report['recall']['median_ms']:.3f} ms p95={report['recall']['p95_ms']:.3f} ms")
        print(f"Aktivierung Median={report['activation']['median_ms']:.3f} ms "
              f"p95={report['activation']['p95_ms']:.3f} ms "
              f"geprüft={report['activation']['evaluated_edges']}/{report['parameters']['activation_budget']}")
        return
    print(
        f"nodes={storage['nodes']} edges={storage['edges']} "
        f"database_bytes={storage['total_bytes']}"
    )
    print(
        f"recall median={report['recall']['median_ms']:.3f} ms "
        f"p95={report['recall']['p95_ms']:.3f} ms"
    )
    print(
        f"activation median={report['activation']['median_ms']:.3f} ms "
        f"p95={report['activation']['p95_ms']:.3f} ms "
        f"evaluated={report['activation']['evaluated_edges']}/"
        f"{report['parameters']['activation_budget']}"
    )


@localized_cli
def main(argv: list[str] | None = None) -> int:
    parser = LanguageParser(
        description="Create isolated NSS scale fixtures and measure recall/activation."
    )
    parser.add_argument("mode", choices=("create", "learn", "measure"))
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--neurofs")
    parser.add_argument("--nodes", type=int, default=100_000)
    parser.add_argument("--edges", type=int, default=1_000_000)
    parser.add_argument("--claims", type=int, default=10_000)
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--root-node", type=int, default=1)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--budget", type=int, default=256)
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--json", action="store_true")
    arguments = parser.parse_args(argv)

    try:
        core = _core_path(arguments.neurofs)
        database = arguments.database.expanduser().resolve()
        fixture: dict[str, Any] | None = None
        if arguments.mode == "create":
            fixture = create_fixture(core, database, arguments.nodes, arguments.edges)
        elif arguments.mode == "learn":
            fixture = learn_fixture(core, database, arguments.claims, arguments.batch_size)
        report = measure(
            core,
            database,
            root_node=arguments.root_node,
            depth=arguments.depth,
            limit=arguments.limit,
            budget=arguments.budget,
            runs=arguments.runs,
        )
        if fixture is not None:
            report["fixture"] = fixture
            report["notes"]["fixture_build_is_production_learning"] = (
                fixture["mode"] == "core-learn-batch"
            )
        _write_report(report, arguments.json)
        return 0
    except (BenchmarkError, OSError, sqlite3.Error, ValueError) as error:
        if arguments.json:
            sys.stderr.buffer.write(
                json.dumps({"error": diagnostic(error)}, ensure_ascii=False).encode("utf-8") + b"\n"
            )
        else:
            print(error_text(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
