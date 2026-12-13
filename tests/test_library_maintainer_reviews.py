import importlib.util
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("maintainer_reviews", Path(__file__).resolve().parents[1] / "tools/library_maintainer/plex_library_maintainer.py")
lm = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = lm
spec.loader.exec_module(lm)


class ReviewTests(unittest.TestCase):
    def test_review_categories(self):
        for message, expected in [
            ("[REVIEW] example: multiple Plex identities share this folder: A, B", "multiple_identities"),
            ("[REVIEW] example: missing title", "missing_title"),
            ("[REVIEW] example: M2 blocked: ambiguous associated file: a.srt", "ambiguous_association"),
            ("[REVIEW] source folder does not exist: example", "missing_source"),
        ]:
            with self.subTest(message=message):
                self.assertEqual(lm.review_reason(message), expected)

    def test_edition_position(self):
        self.assertEqual(lm.rename_category("Example {edition-Extended} (2000)", "Example (2000) {edition-Extended}", "Example", 2000), "edition_format")
        self.assertIsNone(lm.positioned_edition_marker("Example {edition-A} {edition-B}"))

    def test_association_members(self):
        data = {"schema_version": 1, "primary_title": {"title": "Main", "year": 2000},
                "associated_titles": [{"title": "Short", "year": 2001}]}
        self.assertEqual(lm.association_members(data), {("Main", 2000), ("Short", 2001)})
        with self.assertRaises(ValueError):
            lm.association_members(dict(data, schema_version=2))

    def test_review_preview_rows(self):
        folder = Path("Example (2000)")
        rows = list(lm.association_preview_rows({folder: {("Example", 2000), ("Short", 2001)}}))
        self.assertEqual(rows, [(str(folder), "Example", 2000, "Short", 2001, "")])

    def test_review_import(self):
        import csv
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "Example (2000)"
            folder.mkdir()
            path = Path(tmp) / "review.tsv"
            cases = {folder: {("Example", 2000), ("Short", 2001)}}
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle, delimiter="\t")
                writer.writerow(lm.REVIEW_FIELDS)
                writer.writerow([str(folder), "Example", 2000, "Short", 2001, "ASSOCIATE"])
            self.assertEqual(lm.apply_association_review(path, cases, False, lambda *args: None), 0)
            self.assertFalse((folder / "plextools.json").exists())
            with self.assertRaises(ValueError):
                lm.apply_association_review(path, {}, False, lambda *args: None)
