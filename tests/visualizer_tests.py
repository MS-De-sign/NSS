import importlib.util
import io
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("neurofs_visualizer", REPO / "ui" / "server.py")
visualizer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(visualizer)


class VisualizerTests(unittest.TestCase):
    def test_foreign_listener_uses_next_available_port(self):
        class ForeignHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_error(404)

            def log_message(self, format, *args):
                pass

        foreign = ThreadingHTTPServer(("127.0.0.1", 0), ForeignHandler)
        thread = threading.Thread(target=foreign.serve_forever, daemon=True)
        thread.start()
        started = None
        try:
            database = Path("foreign-port-test.db").resolve()
            activity = database.parent / "activity"
            started, state, port = visualizer.create_visualizer_server(
                "127.0.0.1", foreign.server_port, database, activity, attempts=5
            )
            self.assertEqual(state, "started")
            self.assertNotEqual(port, foreign.server_port)
        finally:
            if started is not None:
                started.server_close()
            foreign.shutdown()
            foreign.server_close()

    def test_matching_visualizer_is_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "knowledge.db"
            activity = Path(directory) / "activity"
            running = visualizer.VisualizerServer(
                ("127.0.0.1", 0), database, activity
            )
            thread = threading.Thread(target=running.serve_forever, daemon=True)
            thread.start()
            try:
                server, state, port = visualizer.create_visualizer_server(
                    "127.0.0.1", running.server_port, database, activity
                )
                self.assertIsNone(server)
                self.assertEqual(state, "existing")
                self.assertEqual(port, running.server_port)
                for language, suffix, message in (
                    ("english", "?language=english", "Reusing the existing instance."),
                    ("german", "", "Die vorhandene Instanz wird verwendet."),
                ):
                    output = io.StringIO()
                    with redirect_stdout(output):
                        result = visualizer.main([
                            "--language", language, "--no-browser", "--db", str(database),
                            "--port", str(port), "--activity-dir", str(activity),
                        ])
                    self.assertEqual(result, 0)
                    self.assertIn(f"http://127.0.0.1:{port}/{suffix}\n", output.getvalue())
                    self.assertIn(message, output.getvalue())
            finally:
                running.shutdown()
                running.server_close()

    def test_091_assets_include_bulk_filter_toggle_and_deep_zoom(self):
        application = (REPO / "ui" / "app.js").read_text(encoding="utf-8")
        page = (REPO / "ui" / "index.html").read_text(encoding="utf-8")

        self.assertIn('allEnabled ? "Alle ausblenden" : "Alle zeigen"', application)
        self.assertIn("state.enabledTypes = allEnabled ? new Set() : new Set(types)", application)
        self.assertIn("const MAX_ZOOM = 25", application)
        self.assertIn("function setZoom", application)
        self.assertIn("Scrollen zum Zoomen (bis 25×)", page)
        self.assertEqual(visualizer.VisualizerHandler.server_version, "NSSVisualizer/1.4.29")

    def test_database_text_supports_utf8_and_legacy_windows_umlauts(self):
        self.assertEqual(visualizer.decode_database_text("Wärme".encode("utf-8")), "Wärme")
        self.assertEqual(visualizer.decode_database_text("Wärme".encode("cp1252")), "Wärme")

    def test_linux_and_macos_default_database_paths(self):
        linux = visualizer.default_database_path(
            platform_name="posix",
            system_platform="linux",
            environment={"XDG_DATA_HOME": "/srv/neuro-data"},
            home=Path("/home/test"),
        )
        fallback = visualizer.default_database_path(
            platform_name="posix",
            system_platform="linux",
            environment={},
            home=Path("/home/test"),
        )
        macos = visualizer.default_database_path(
            platform_name="posix",
            system_platform="darwin",
            environment={},
            home=Path("/Users/test"),
        )
        self.assertEqual(linux, Path("/srv/neuro-data/nss/knowledge.db"))
        self.assertEqual(fallback, Path("/home/test/.local/share/nss/knowledge.db"))
        self.assertEqual(
            macos,
            Path("/Users/test/Library/Application Support/NSS/knowledge.db"),
        )

    def test_092_assets_include_last_request_and_live_modes(self):
        application = (REPO / "ui" / "app.js").read_text(encoding="utf-8")
        page = (REPO / "ui" / "index.html").read_text(encoding="utf-8")

        self.assertIn('data-mode="last"', page)
        self.assertIn('data-mode="live"', page)
        self.assertIn("/api/activity?latest=", application)
        self.assertIn("function rebuildTraceState", application)
        self.assertIn("Live-Wiedergabe", application)

    def test_linux_launchers_cover_all_public_entry_points(self):
        expected = {
            "build.sh",
            "nss.sh",
            "neurofs.sh",
            "start-mcp.sh",
            "start-visualizer.sh",
            "analyze.sh",
            "ask.sh",
        }
        for name in expected:
            content = (REPO / "scripts" / name).read_text(encoding="utf-8")
            self.assertTrue(content.startswith("#!/bin/sh\n"), name)
            self.assertNotIn("\r\n", content, name)
            self.assertIn("set -eu", content, name)
        nss = (REPO / "scripts" / "nss.sh").read_text(encoding="utf-8")
        self.assertIn("XDG_DATA_HOME", nss)
        self.assertIn("exec \"$core\"", nss)

    def test_activity_reader_streams_current_run_and_keeps_latest(self):
        with tempfile.TemporaryDirectory() as directory:
            activity_dir = Path(directory)
            runs = activity_dir / "runs"
            runs.mkdir()
            event_file = runs / "run-a.jsonl"
            event_file.write_text(
                "\n".join(
                    (
                        json.dumps({"sequence": 0, "kind": "start", "root_node_id": 1}),
                        json.dumps({"sequence": 1, "kind": "edge", "edge_id": 7, "accepted": True}),
                        "{partial",
                    )
                ),
                encoding="utf-8",
            )
            (activity_dir / "current.json").write_text(
                json.dumps({"runId": "run-a", "status": "running", "eventFile": event_file.name}),
                encoding="utf-8",
            )
            (activity_dir / "latest.json").write_text(
                json.dumps({"runId": "run-old", "status": "complete", "events": []}),
                encoding="utf-8",
            )

            activity = visualizer.read_activity(activity_dir)
            self.assertEqual(activity["current"]["runId"], "run-a")
            self.assertEqual(len(activity["current"]["events"]), 2)
            self.assertEqual(activity["latest"]["runId"], "run-old")
            self.assertEqual(visualizer.read_activity_events(activity_dir, "../secret"), [])
            unchanged = visualizer.read_activity(activity_dir, "run-old")
            self.assertIsNone(unchanged["latest"])
            self.assertTrue(unchanged["latestUnchanged"])

    def test_missing_database_returns_empty_graph(self):
        graph = visualizer.read_graph(Path("this-database-does-not-exist.db"))
        self.assertEqual(graph["nodes"], [])
        self.assertEqual(graph["edges"], [])

    def test_graph_contains_nodes_edges_and_evidence_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "knowledge.db"
            with closing(sqlite3.connect(database)) as connection:
                connection.executescript("""
                    CREATE TABLE nodes (id INTEGER PRIMARY KEY, type TEXT, name TEXT);
                    CREATE TABLE edges (
                        id INTEGER PRIMARY KEY, source_node_id INTEGER, target_node_id INTEGER,
                        relation TEXT, weight REAL, confidence REAL, created_at TEXT,
                        last_access TEXT, access_count INTEGER
                    );
                    CREATE TABLE edge_evidence (
                        id INTEGER PRIMARY KEY, edge_id INTEGER, stance INTEGER
                    );
                    INSERT INTO nodes VALUES (1, 'concept', 'NeuroFS'), (2, 'idea', 'Visualisierung');
                    INSERT INTO edges VALUES (7, 1, 2, 'ZEIGT', 1.5, .8, 'now', 'now', 4);
                    INSERT INTO edge_evidence VALUES (1, 7, 1), (2, 7, -1), (3, 7, 1);
                """)
                connection.commit()

            graph = visualizer.read_graph(database)
            self.assertEqual(graph["meta"]["nodeCount"], 2)
            self.assertEqual(graph["edges"][0]["relation"], "ZEIGT")
            self.assertEqual(graph["edges"][0]["supportCount"], 2)
            self.assertEqual(graph["edges"][0]["contradictionCount"], 1)
            self.assertEqual(graph["edges"][0]["qualifiers"], {})
            with closing(sqlite3.connect(database)) as connection:
                connection.execute("ALTER TABLE edges ADD COLUMN qualifiers TEXT NOT NULL DEFAULT '{}'")
                connection.execute("UPDATE edges SET qualifiers=? WHERE id=7", ('{"count":2}',))
                connection.commit()
            qualified_graph = visualizer.read_graph(database)
            self.assertEqual(qualified_graph["edges"][0]["qualifiers"], {"count": 2})
            self.assertEqual(qualified_graph["edges"][0]["supportCount"], 2)


if __name__ == "__main__":
    unittest.main()
