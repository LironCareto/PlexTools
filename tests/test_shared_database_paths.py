"""Regression tests for shared read-only database access and path translation."""
import argparse
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.database import open_readonly
from plextools_core.paths import apply_path_maps, config_path_maps, parse_path_map


class SharedDatabaseTests(unittest.TestCase):
    def test_readonly_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.db"
            conn = sqlite3.connect(str(path))
            try:
                conn.execute("CREATE TABLE example (value TEXT)")
                conn.execute("INSERT INTO example VALUES ('sample')")
                conn.commit()
            finally:
                conn.close()

            conn = open_readonly(path)
            try:
                self.assertEqual(conn.execute("SELECT value FROM example").fetchone()["value"], "sample")
                self.assertEqual(conn.execute("PRAGMA query_only").fetchone()[0], 1)
                with self.assertRaises(sqlite3.OperationalError):
                    conn.execute("DELETE FROM example")
                conn.execute("PRAGMA query_only = OFF")
                with self.assertRaises(sqlite3.OperationalError):
                    conn.execute("DELETE FROM example")
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM example").fetchone()[0], 1)
            finally:
                conn.close()

    def test_missing_database_is_not_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing.db"
            with self.assertRaises(FileNotFoundError):
                open_readonly(path)
            self.assertFalse(path.exists())


class SharedPathTests(unittest.TestCase):
    def test_path_mapping(self):
        mappings = config_path_maps({"path_maps": ["/catalogue/=/local/", "/catalogue/sub=/other"]})
        for source, expected in (
            ("/catalogue", Path("/local")),
            ("/catalogue/example.mkv", Path("/local/example.mkv")),
            ("/catalogue\\example.mkv", Path("/local/example.mkv")),
            ("/catalogue/sub/example.mkv", Path("/local/sub/example.mkv")),
            ("/catalogue-other/example.mkv", Path("/catalogue-other/example.mkv")),
        ):
            with self.subTest(source=source):
                self.assertEqual(apply_path_maps(source, mappings), expected)

    def test_mapping_validation(self):
        for config in ({}, {"path_maps": None}, {"path_maps": []}):
            with self.subTest(config=config):
                self.assertEqual(config_path_maps(config), [])
        for raw in ("not a list", [1], ["invalid"], ["=target"], ["source="]):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    config_path_maps({"path_maps": raw})
        for value in ("invalid", "=target", "source="):
            with self.subTest(value=value):
                with self.assertRaises(argparse.ArgumentTypeError):
                    parse_path_map(value)
