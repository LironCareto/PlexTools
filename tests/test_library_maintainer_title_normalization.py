"""Regression tests for canonical movie title punctuation."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class TitleNormalizationTests(unittest.TestCase):
    def test_punctuation(self):
        for original, expected in [
            ("Alien: Romulus", "Alien. Romulus"),
            ("C.S.A.: The Confederate States of America", "C.S.A. The Confederate States of America"),
            ("Les Couloirs du temps : Les Visiteurs II", "Les Couloirs du temps. Les Visiteurs II"),
            ("Who Framed Roger Rabbit?", "Who Framed Roger Rabbit"),
            ("¿Qué  pasó?", "Qué pasó"),
            ("Wait... What?", "Wait... What"),
            ("Example . Title", "Example. Title"),
        ]:
            with self.subTest(original=original):
                self.assertEqual(lm.canonical_title_component(original), expected)

    def test_folder_and_edition(self):
        self.assertEqual(lm.canonical_folder_name("Example: Title?", 2000, "{edition-Extended}"),
                         "Example. Title (2000) {edition-Extended}")
        self.assertEqual(lm.canonical_folder_name("Example:", None), "Example")
