#!/usr/bin/env python3
"""Dependency-free local web server for the NSS graph visualizer."""

from __future__ import annotations

from contextlib import closing
import errno
import json
import mimetypes
import os
import socket
import sqlite3
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen


UI_ROOT = Path(__file__).resolve().parent
APP_ROOT = UI_ROOT.parent
sys.path.insert(0, str(APP_ROOT / "tools"))
from nss_language import LanguageParser, english, localized_cli

NSS_VERSION = (APP_ROOT / "VERSION").read_text(encoding="utf-8").strip()
NEUROFS_VERSION = NSS_VERSION  # Legacy import compatibility.


def default_database_path(
    platform_name: str = os.name,
    system_platform: str = sys.platform,
    environment: dict[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    values = os.environ if environment is None else environment
    home_path = Path.home() if home is None else home
    if platform_name == "nt" and values.get("LOCALAPPDATA"):
        new_path = Path(values["LOCALAPPDATA"]) / "NSS" / "knowledge.db"
        legacy_path = Path(values["LOCALAPPDATA"]) / "NeuroFS" / "knowledge.db"
        return new_path if new_path.exists() or not legacy_path.exists() else legacy_path
    if system_platform == "darwin":
        new_path = home_path / "Library" / "Application Support" / "NSS" / "knowledge.db"
        legacy_path = home_path / "Library" / "Application Support" / "NeuroFS" / "knowledge.db"
        return new_path if new_path.exists() or not legacy_path.exists() else legacy_path
    data_home = Path(values.get("XDG_DATA_HOME", home_path / ".local" / "share"))
    new_path = data_home / "nss" / "knowledge.db"
    legacy_path = data_home / "neurofs" / "knowledge.db"
    return new_path if new_path.exists() or not legacy_path.exists() else legacy_path


DEFAULT_DB = default_database_path()
MAX_GRAPH_NODES = 2500
MAX_GRAPH_EDGES = 8000
MAX_ACTIVITY_EVENTS = 5002


def decode_database_text(value: bytes) -> str:
    """Decode current UTF-8 text and legacy Windows text without mojibake."""
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        return value.decode("cp1252", errors="replace")


def read_graph(database: Path, limit: int = MAX_GRAPH_NODES) -> dict:
    """Read a consistent, non-mutating graph snapshot from an NSS database."""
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
                columns = {row["name"] for row in connection.execute("PRAGMA table_info(edges)")}
                qualifier_sql = "e.qualifiers" if "qualifiers" in columns else "'{}'"
                query = f"""
                    SELECT e.id, e.source_node_id, e.target_node_id, e.relation,
                           e.weight, e.confidence, e.created_at, e.last_access,
                           e.access_count, {qualifier_sql} AS qualifiers, {evidence_fields}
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
                        "qualifiers": json.loads(row["qualifiers"]),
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


def read_json_object(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}


def read_activity_events(activity_dir: Path, event_file: str) -> list[dict]:
    if not event_file or Path(event_file).name != event_file:
        return []
    path = (activity_dir / "runs" / event_file).resolve()
    runs_dir = (activity_dir / "runs").resolve()
    if path.parent != runs_dir or not path.is_file():
        return []
    events: list[dict] = []
    try:
        with path.open("r", encoding="utf-8", errors="replace") as stream:
            for line in stream:
                if len(events) >= MAX_ACTIVITY_EVENTS:
                    break
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(event, dict):
                    events.append(event)
    except OSError:
        return []
    return events


def read_activity(activity_dir: Path, known_latest_run: str = "") -> dict:
    """Read the bounded runtime trace without touching the knowledge database."""
    current = read_json_object(activity_dir / "current.json")
    latest = read_json_object(activity_dir / "latest.json")
    if current.get("status") == "running" and not isinstance(current.get("events"), list):
        current["events"] = read_activity_events(
            activity_dir, str(current.get("eventFile", ""))
        )
    elif current:
        current.pop("events", None)
    latest_unchanged = bool(
        known_latest_run and latest.get("runId") == known_latest_run
    )
    return {
        "current": current or None,
        "latest": None if latest_unchanged else latest or None,
        "latestUnchanged": latest_unchanged,
    }


class VisualizerHandler(BaseHTTPRequestHandler):
    server_version = f"NSSVisualizer/{NSS_VERSION}"

    def log_message(self, format: str, *args) -> None:
        if self.path.startswith(("/api/activity", "/api/health")):
            return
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
            self.send_json({
                "ok": True,
                "service": "nss-visualizer",
                "version": NSS_VERSION,
                "database": str(self.server.database),
                "activityDirectory": str(self.server.activity_dir),
            })
            return
        if parsed.path == "/api/graph":
            query = parse_qs(parsed.query)
            try:
                limit = int(query.get("limit", [MAX_GRAPH_NODES])[0])
            except ValueError:
                limit = MAX_GRAPH_NODES
            self.send_json(read_graph(self.server.database, limit))
            return
        if parsed.path == "/api/activity":
            query = parse_qs(parsed.query)
            known_latest = str(query.get("latest", [""])[0])
            self.send_json(read_activity(self.server.activity_dir, known_latest))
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
    allow_reuse_address = False

    def server_bind(self) -> None:
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, address, database: Path, activity_dir: Path | None = None):
        super().__init__(address, VisualizerHandler)
        self.database = database
        self.activity_dir = activity_dir or database.parent / "activity"


def normalized_path(value: str | Path) -> str:
    return os.path.normcase(str(Path(value).expanduser().resolve()))


def running_visualizer(
    host: str, port: int, database: Path, activity_dir: Path
) -> bool:
    """Return true only when this port serves the requested NSS visualizer."""
    try:
        with urlopen(f"http://{host}:{port}/api/health", timeout=0.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        looks_like_visualizer = payload.get("service") == "nss-visualizer" or (
            payload.get("ok") is True
            and "database" in payload
            and "activityDirectory" in payload
        )
        return bool(
            looks_like_visualizer
            and normalized_path(payload["database"]) == normalized_path(database)
            and normalized_path(payload["activityDirectory"])
            == normalized_path(activity_dir)
        )
    except HTTPError as error:
        error.close()
        return False
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, ValueError):
        return False


def create_visualizer_server(
    host: str,
    requested_port: int,
    database: Path,
    activity_dir: Path,
    attempts: int = 50,
) -> tuple[VisualizerServer | None, str, int]:
    """Reuse a matching instance or bind the first available local port."""
    if requested_port == 0:
        server = VisualizerServer((host, 0), database, activity_dir)
        return server, "started", server.server_port

    for candidate in range(requested_port, min(65536, requested_port + attempts)):
        if running_visualizer(host, candidate, database, activity_dir):
            return None, "existing", candidate
        try:
            server = VisualizerServer((host, candidate), database, activity_dir)
            return server, "started", server.server_port
        except OSError as error:
            address_in_use = error.errno in (errno.EADDRINUSE, 10048) or getattr(
                error, "winerror", None
            ) == 10048
            if not address_in_use:
                raise
    raise OSError(
        errno.EADDRINUSE,
        (f"No free port between {requested_port} and {requested_port + attempts - 1}"
         if english() else f"Kein freier Port zwischen {requested_port} und {requested_port + attempts - 1}"),
    )


@localized_cli
def main(argv=None) -> int:
    parser = LanguageParser(description="Start the local NSS 3D visualizer")
    parser.add_argument("--db", type=Path, default=Path(os.environ.get("NSS_DB", os.environ.get("NEUROFS_DB", DEFAULT_DB))))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--activity-dir", type=Path)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    database = args.db.expanduser().resolve()
    activity_dir = (
        args.activity_dir.expanduser().resolve()
        if args.activity_dir
        else Path(os.environ.get("NSS_ACTIVITY_DIR", os.environ.get("NEUROFS_ACTIVITY_DIR", database.parent / "activity"))).resolve()
    )
    server, state, selected_port = create_visualizer_server(
        args.host, args.port, database, activity_dir
    )
    url = f"http://{args.host}:{selected_port}/"
    if english():
        # Language belongs to the tab, including when another tab owns the server.
        url += "?language=english"
    if state == "existing":
        print(f"NSS 3D is already running at {url}" if english() else f"NSS 3D läuft bereits auf {url}")
        print("Reusing the existing instance." if english() else "Die vorhandene Instanz wird verwendet.")
        if not args.no_browser:
            webbrowser.open(url)
        return 0
    if selected_port != args.port and args.port != 0:
        print(f"Port {args.port} is busy. Using port {selected_port}." if english()
              else f"Port {args.port} ist bereits belegt. Verwende Port {selected_port}.")
    print(f"NSS 3D is running at {url}" if english() else f"NSS 3D läuft auf {url}")
    print(f"Database: {server.database}" if english() else f"Datenbank: {server.database}")
    print(f"Activity: {server.activity_dir}" if english() else f"Aktivität: {server.activity_dir}")
    print("Press Ctrl+C to stop" if english() else "Beenden mit Strg+C")
    if not args.no_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nNSS 3D stopped." if english() else "\nNSS 3D beendet.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
