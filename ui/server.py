#!/usr/bin/env python3
"""Dependency-free local web server for the NeuroFS graph visualizer."""

from __future__ import annotations

import argparse
from contextlib import closing
import json
import mimetypes
import os
import sqlite3
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


UI_ROOT = Path(__file__).resolve().parent
DEFAULT_DB = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "NeuroFS" / "knowledge.db"
MAX_GRAPH_NODES = 2500
MAX_GRAPH_EDGES = 8000


def decode_database_text(value: bytes) -> str:
    """Decode current UTF-8 text and legacy Windows text without mojibake."""
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        return value.decode("cp1252", errors="replace")


def read_graph(database: Path, limit: int = MAX_GRAPH_NODES) -> dict:
    """Read a consistent, non-mutating graph snapshot from a NeuroFS database."""
    result = {
        "nodes": [],
        "edges": [],
        "meta": {
            "database": str(database),
            "nodeCount": 0,
            "edgeCount": 0,
            "visibleNodeCount": 0,
            "visibleEdgeCount": 0,
            "truncated": False,
        },
    }
    if not database.is_file():
        return result

    safe_limit = max(1, min(int(limit), MAX_GRAPH_NODES))
    uri = database.resolve().as_uri() + "?mode=ro"
    try:
        # Disabling the statement cache ensures Windows releases read-only files
        # immediately after a snapshot (important for database moves/backups).
        with closing(sqlite3.connect(uri, uri=True, timeout=2.0, cached_statements=0)) as connection:
            connection.text_factory = decode_database_text
            connection.row_factory = sqlite3.Row
            tables = {
                row["name"]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            if not {"nodes", "edges"}.issubset(tables):
                return result

            totals = connection.execute(
                "SELECT (SELECT COUNT(*) FROM nodes), (SELECT COUNT(*) FROM edges)"
            ).fetchone()
            result["meta"]["nodeCount"] = totals[0]
            result["meta"]["edgeCount"] = totals[1]

            nodes = connection.execute(
                """
                SELECT n.id, n.type, n.name,
                       COUNT(DISTINCT e.id) AS degree,
                       COALESCE(SUM(e.access_count), 0) AS activity
                  FROM nodes n
                  LEFT JOIN edges e
                    ON e.source_node_id = n.id OR e.target_node_id = n.id
                 GROUP BY n.id, n.type, n.name
                 ORDER BY degree DESC, activity DESC, n.id ASC
                 LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
            node_ids = {row["id"] for row in nodes}
            result["nodes"] = [
                {
                    "id": row["id"],
                    "type": row["type"],
                    "name": row["name"],
                    "degree": row["degree"],
                    "activity": row["activity"],
                }
                for row in nodes
            ]

            if node_ids:
                placeholders = ",".join("?" for _ in node_ids)
                evidence_join = ""
                evidence_fields = "0 AS support_count, 0 AS contradiction_count"
                if "edge_evidence" in tables:
                    evidence_join = """
                        LEFT JOIN edge_evidence ev ON ev.edge_id = e.id
                    """
                    evidence_fields = """
                        SUM(CASE WHEN ev.stance = 1 THEN 1 ELSE 0 END) AS support_count,
                        SUM(CASE WHEN ev.stance = -1 THEN 1 ELSE 0 END) AS contradiction_count
                    """
                query = f"""
                    SELECT e.id, e.source_node_id, e.target_node_id, e.relation,
                           e.weight, e.confidence, e.created_at, e.last_access,
                           e.access_count, {evidence_fields}
                      FROM edges e
                      {evidence_join}
                     WHERE e.source_node_id IN ({placeholders})
                       AND e.target_node_id IN ({placeholders})
                     GROUP BY e.id
                     ORDER BY (e.weight * e.confidence) DESC, e.id ASC
                     LIMIT ?
                """
                params = (*node_ids, *node_ids, MAX_GRAPH_EDGES)
                edges = connection.execute(query, params).fetchall()
                result["edges"] = [
                    {
                        "id": row["id"],
                        "source": row["source_node_id"],
                        "target": row["target_node_id"],
                        "relation": row["relation"],
                        "weight": row["weight"],
                        "confidence": row["confidence"],
                        "createdAt": row["created_at"],
                        "lastAccess": row["last_access"],
                        "accessCount": row["access_count"],
                        "supportCount": row["support_count"],
                        "contradictionCount": row["contradiction_count"],
                    }
                    for row in edges
                ]

            result["meta"]["visibleNodeCount"] = len(result["nodes"])
            result["meta"]["visibleEdgeCount"] = len(result["edges"])
            result["meta"]["truncated"] = (
                totals[0] > len(result["nodes"]) or totals[1] > len(result["edges"])
            )
            return result
    except sqlite3.Error as error:
        result["meta"]["error"] = str(error)
        return result


class VisualizerHandler(BaseHTTPRequestHandler):
    server_version = "NeuroFSVisualizer/0.9.1"

    def log_message(self, format: str, *args) -> None:
        sys.stdout.write("[%s] %s\n" % (self.log_date_time_string(), format % args))

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self.send_json({"ok": True, "database": str(self.server.database)})
            return
        if parsed.path == "/api/graph":
            query = parse_qs(parsed.query)
            try:
                limit = int(query.get("limit", [MAX_GRAPH_NODES])[0])
            except ValueError:
                limit = MAX_GRAPH_NODES
            self.send_json(read_graph(self.server.database, limit))
            return

        relative = "index.html" if parsed.path in ("", "/") else parsed.path.lstrip("/")
        requested = (UI_ROOT / relative).resolve()
        if UI_ROOT not in requested.parents and requested != UI_ROOT:
            self.send_error(403)
            return
        if not requested.is_file():
            self.send_error(404)
            return
        body = requested.read_bytes()
        content_type = mimetypes.guess_type(requested.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class VisualizerServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, database: Path):
        super().__init__(address, VisualizerHandler)
        self.database = database


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the local NeuroFS 3D visualizer")
    parser.add_argument("--db", type=Path, default=Path(os.environ.get("NEUROFS_DB", DEFAULT_DB)))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    server = VisualizerServer((args.host, args.port), args.db.expanduser().resolve())
    url = f"http://{args.host}:{server.server_port}/"
    print(f"NeuroFS 3D läuft auf {url}")
    print(f"Datenbank: {server.database}")
    print("Beenden mit Strg+C")
    if not args.no_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nNeuroFS 3D beendet.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
