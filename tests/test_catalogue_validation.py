"""Read-only compatibility check against a synthetic catalogue."""
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_catalogue import validate_catalogue


class CatalogueValidationTests(unittest.TestCase):
    def test_counts_only_and_query_only_compatibility(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE library_sections (id INTEGER, section_type INTEGER);
            CREATE TABLE metadata_items (
                id INTEGER, library_section_id INTEGER, metadata_type INTEGER,
                title TEXT, year INTEGER, parent_id INTEGER, "index" INTEGER
            );
            CREATE TABLE media_items (id INTEGER, metadata_item_id INTEGER);
            CREATE TABLE media_parts (id INTEGER, media_item_id INTEGER, file TEXT);
            INSERT INTO library_sections VALUES (1,1),(2,2);
            INSERT INTO metadata_items VALUES
                (1,1,1,'Example',2000,NULL,NULL),
                (2,2,2,'Series',2000,NULL,NULL),
                (3,2,3,'Season',NULL,2,1),
                (4,2,4,'Episode',NULL,3,1),
                (5,2,4,'Episode',NULL,3,2);
            INSERT INTO media_items VALUES (1,1),(4,4),(5,5);
            INSERT INTO media_parts VALUES
                (1,1,'movie.mkv'),(4,4,'shared.mkv'),(5,5,'shared.mkv');
            PRAGMA query_only = ON;
        """)
        counts = validate_catalogue(conn)
        self.assertEqual(counts, {
            "movie_libraries": 1, "series_libraries": 1,
            "movie_parts": 1, "episode_parts": 2,
            "complete_episode_parts": 2, "incomplete_episode_parts": 0,
            "shared_episode_paths": 1, "missing_episode_paths": 0,
        })
        self.assertEqual(conn.execute("PRAGMA query_only").fetchone()[0], 1)
