"""Regression tests for diagnostic movie-name residue analysis."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class ResidueTests(unittest.TestCase):
    def test_examples(self):
        for name, title, year, status, edition in [
            ("The Boondock Saints Director's Cut (1999) [1080p] [BluRay] [YTS.MX]", "The Boondock Saints", 1999, "EDITION", "Director's Cut"),
            ("The Final Cut (2004)", "The Final Cut", 2004, "CLEAN", ""),
            ("Uncut Gems (2019)", "Uncut Gems", 2019, "CLEAN", ""),
            ("Alien (1979) [1080p] [YTS.MX]", "Alien", 1979, "TECHNICAL", ""),
            ("Blade Runner (1982) Japanese Festival Version", "Blade Runner", 1982, "EDITION", "Japanese Festival Version"),
            ("Walk the Line {edition-Extended edition} (2005)", "Walk the Line", 2005, "EDITION", "Extended edition"),
            ("Alien (1979) mystery", "Alien", 1979, "UNKNOWN", ""),
            ("Alien (1979) {edition-Uncut} {edition-Extended}", "Alien", 1979, "UNKNOWN", ""),
            ("Different title (1979)", "Alien", 1979, "UNMATCHED", ""),
            ("Alien³ (1992)", "Alien 3", 1992, "CLEAN", ""),
            ("Dali (2000) [720p_25fps_H264-128kbit_AAC]", "Dalí", 2000, "TECHNICAL", ""),
            ("Example (2000) Remastered", "Example", 2000, "EDITION", "Remastered"),
        ]:
            with self.subTest(name=name):
                actual, _, candidate, _ = lm.analyze_title_residue(name, title, year)
                self.assertEqual((actual, candidate), (status, edition))

    def test_parser(self):
        self.assertTrue(lm.build_parser().parse_args(["--analyze-residue"]).analyze_residue)
