"""Synthetic series hierarchy and shared indexed path coverage."""
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.inventory import episode_parts, indexed_path_groups


class SeriesInventoryTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript("""
            CREATE TABLE metadata_items (
                id INTEGER PRIMARY KEY, library_section_id INTEGER,
                metadata_type INTEGER, title TEXT, year INTEGER,
                parent_id INTEGER, "index" INTEGER
            );
            CREATE TABLE media_items (id INTEGER, metadata_item_id INTEGER);
            CREATE TABLE media_parts (id INTEGER, media_item_id INTEGER, file TEXT);
            INSERT INTO metadata_items VALUES
                (1, 10, 2, 'Example Show', 2000, NULL, NULL),
                (2, 10, 3, 'Specials', NULL, 1, 0),
                (3, 10, 3, 'Season 1', NULL, 1, 1),
                (4, 10, 4, 'Pilot', NULL, 3, 1),
                (5, 10, 4, 'Pilot', NULL, 3, 2),
                (6, 10, 4, 'Special', NULL, 2, 1),
                (7, 10, 4, 'Orphan', NULL, 99, 1),
                (8, 10, 3, 'Broken season', NULL, 99, 2),
                (9, 10, 4, 'Broken show', NULL, 8, 1),
                (10, 20, 2, 'Other show', 2001, NULL, NULL),
                (11, 20, 3, 'Other season', NULL, 10, 1),
                (12, 10, 4, 'Wrong library', NULL, 11, 1),
                (13, 10, 4, 'Wrong type', NULL, 1, 1),
                (14, 20, 4, 'Other episode', NULL, 11, 1);
            INSERT INTO media_items VALUES
                (4,4),(40,4),(5,5),(6,6),(7,7),(9,9),(12,12),(13,13),(14,14);
            INSERT INTO media_parts VALUES
                (4,4,'shared.mkv'),(40,40,'alternate.mkv'),(5,5,'shared.mkv'),
                (6,6,'special.mkv'),(7,7,NULL),(9,9,'broken.mkv'),
                (12,12,'wrong.mkv'),(13,13,''),(14,14,'other.mkv');
        """)

    def test_hierarchy_and_library_scope(self):
        rows = episode_parts(self.conn, [10])
        self.assertEqual(len(rows), 8)
        complete = [r for r in rows if r["hierarchy_status"] == "complete"]
        self.assertEqual([r["metadata_id"] for r in complete], [6, 4, 4, 5])
        self.assertEqual([r["season_number"] for r in complete], [0, 1, 1, 1])
        self.assertTrue(all(r["show_id"] == 1 for r in complete))
        by_id = {r["metadata_id"]: r for r in rows}
        for item in (7, 12, 13):
            self.assertEqual(by_id[item]["hierarchy_status"], "missing_or_invalid_season")
            self.assertIsNone(by_id[item]["show_id"])
        self.assertEqual(by_id[9]["hierarchy_status"], "missing_or_invalid_show")
        self.assertEqual([r["metadata_id"] for r in episode_parts(self.conn, [20])], [14])
        self.assertEqual(episode_parts(self.conn, []), [])

    def test_shared_paths_preserve_episode_and_version_identity(self):
        groups, missing = indexed_path_groups(episode_parts(self.conn, [10]))
        self.assertEqual([r["metadata_id"] for r in groups["shared.mkv"]], [4, 5])
        self.assertEqual(groups["alternate.mkv"][0]["media_id"], 40)
        self.assertEqual({r["metadata_id"] for r in missing}, {7, 13})
        self.assertNotIn(None, groups)
        self.assertNotIn("", groups)
