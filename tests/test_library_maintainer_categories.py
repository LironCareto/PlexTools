"""Category safety regressions."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class RenameCategoryTests(unittest.TestCase):
    def test_cosmetic(self):
        for old, new, expected in [
            ("Example; Movie (2000)", "Example. Movie (2000)", "punctuation"),
            ("EXAMPLE (2000)", "Example (2000)", "capitalization"),
            ("Example  Movie (2000)", "Example Movie (2000)", "whitespace"),
            ("EXAMPLE;  Movie (2000)", "Example. Movie (2000)", "cosmetic_mixed"),
            ("Example; Movie (2000) {edition-Uncut}", "Example. Movie (2000) {edition-Uncut}", "punctuation"),
        ]:
            with self.subTest(old=old):
                self.assertEqual(lm.rename_category(old, new, "Example Movie", 2000), expected)

    def test_non_cosmetic(self):
        for old, new in [
            ("Example Director's Cut (2000)", "Example (2000)"),
            ("Example (1999)", "Example (2000)"),
            ("Example (2000) {edition-Uncut}", "Example (2000)"),
            ("ExampleMovie (2000)", "Example Movie (2000)"),
            ("Example (2000) [1080p]", "Example (2000)"),
        ]:
            with self.subTest(old=old):
                self.assertNotIn(lm.rename_category(old, new, "Example", 2000), lm.COSMETIC_CATEGORIES)

    def test_parse(self):
        self.assertEqual(lm.parse_rename_categories(["punctuation,whitespace", "capitalization"]),
                         {"punctuation", "whitespace", "capitalization"})
        self.assertEqual(lm.parse_rename_categories(["cosmetic"]), lm.COSMETIC_CATEGORIES)
        with self.assertRaises(ValueError):
            lm.parse_rename_categories(["typo"])
