#!/usr/bin/env python3
"""Regression tests for duplicate-report visual quality assessment."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as module


class VisualQualityAssessmentTests(unittest.TestCase):
    def test_visual_pair_assessment(self):
        cases = (
            ("sharper", (6, 2.0, 1.0), (6, 3.0, 1.0), "SHARPER", "HIGH"),
            ("cleaner but softer", (6, 3.0, 0.5), (6, 2.0, 1.0),
             "CLEANER BUT SOFTER", "HIGH"),
            ("small differences", (6, 2.05, 1.05), (6, 2.0, 1.0),
             "SIMILAR", "MEDIUM"),
            ("missing metrics", (2, None, None), (6, 2.0, 1.0),
             "INCONCLUSIVE", "LOW"),
        )
        fields = ("samples", "blur", "blockiness")
        for name, left, right, label, confidence in cases:
            with self.subTest(case=name):
                actual = module.classify_visual_pair(
                    dict(zip(fields, left)), dict(zip(fields, right))
                )
                self.assertEqual(actual, (label, confidence))

    def test_visual_columns_are_part_of_export_schema(self):
        for field in (
            "visual_samples",
            "visual_blur",
            "visual_blockiness",
            "visual_assessment",
            "visual_confidence",
            "visual_notes",
        ):
            self.assertIn(field, module.DUPLICATE_TSV_FIELDNAMES)


if __name__ == "__main__":
    unittest.main()
