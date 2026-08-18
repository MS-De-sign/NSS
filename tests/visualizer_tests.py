import importlib.util
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("neurofs_visualizer", REPO / "ui" / "server.py")
visualizer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(visualizer)


class VisualizerTests(unittest.TestCase):
    def test_091_assets_include_bulk_filter_toggle_and_deep_zoom(self):
        application = (REPO / "ui" / "app.js").read_text(encoding="utf-8")
        page = (REPO / "ui" / "index.html").read_text(encoding="utf-8")

        self.assertIn('allEnabled ? "Alle ausblenden" : "Alle zeigen"', application)
        self.assertIn("state.enabledTypes = allEnabled ? new Set() : new Set(types)", application)
        self.assertIn("const MAX_ZOOM = 25", application)
        self.assertIn("function setZoom", application)
        self.assertIn("Scrollen zum Zoomen (bis 25×)", page)
        self.assertEqual(visualizer.VisualizerHandler.server_version, "NeuroFSVisualizer/0.9.1")

    def test_database_text_supports_utf8_and_legacy_windows_umlauts(self):
        self.assertEqual(visualizer.decode_database_text("Wärme".encode("utf-8")), "Wärme")
        self.assertEqual(visualizer.decode_database_text("Wärme".encode("cp1252")), "Wärme")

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


if __name__ == "__main__":
    unittest.main()
