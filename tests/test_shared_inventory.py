"""Synthetic catalogue inventory regression tests."""
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.inventory import MOVIE, EPISODE, catalogue_parts


class CatalogueInventoryTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript("""
            CREATE TABLE metadata_items (
                id INTEGER, library_section_id INTEGER, metadata_type INTEGER,
                title TEXT, year INTEGER
            );
            CREATE TABLE media_items (id INTEGER, metadata_item_id INTEGER);
            CREATE TABLE media_parts (id INTEGER, media_item_id INTEGER, file TEXT);
            INSERT INTO metadata_items VALUES
                (1, 10, 1, 'Example Movie', 2000),
                (2, 20, 4, 'Pilot', NULL),
                (3, 20, 4, 'Pilot', NULL),
                (4, 30, 1, 'Other Library', 2001),
                (5, 20, 2, 'Example Show', NULL);
            INSERT INTO media_items VALUES
                (10, 1), (11, 1), (20, 2), (21, 3), (30, 4), (40, 5);
            INSERT INTO media_parts VALUES
                (3, 10, 'example-a.mkv'), (4, 10, 'example-b.mkv'),
                (1, 11, 'example-alt.mkv'), (5, 20, 'episode-a.mkv'),
                (6, 21, 'episode-b.mkv'), (7, 30, 'other.mkv'),
                (8, 40, 'show.mkv');
        """)

    def test_inventory_selection_and_identity(self):
        for libraries, types, expected in (
            ([10, 20], (MOVIE, EPISODE), [1, 3, 4, 5, 6]),
            ([10, 20], (MOVIE,), [1, 3, 4]),
            ([10, 20], (EPISODE,), [5, 6]),
            ([30], (MOVIE,), [7]),
            ([], (MOVIE, EPISODE), []),
            ([10], (), []),
        ):
            with self.subTest(libraries=libraries, types=types):
                rows = catalogue_parts(self.conn, libraries, metadata_types=types)
                self.assertEqual([row["part_id"] for row in rows], expected)
        rows = catalogue_parts(self.conn, [10, 20])
        self.assertEqual([row["metadata_id"] for row in rows], [1, 1, 1, 2, 3])
        self.assertEqual([row["media_id"] for row in rows], [11, 10, 10, 20, 21])
        self.assertEqual([row["metadata_type"] for row in rows], [MOVIE]*3 + [EPISODE]*2)
        self.assertEqual(rows[0]["file"], "example-alt.mkv")
        self.assertIsNone(rows[-1]["year"])

    def test_version_order_preserves_multipart_relationship(self):
        rows = catalogue_parts(self.conn, [10], metadata_types=(MOVIE,), version_order=True)
        self.assertEqual([row["part_id"] for row in rows], [3, 4, 1])
        self.assertEqual([row["media_id"] for row in rows], [10, 10, 11])
