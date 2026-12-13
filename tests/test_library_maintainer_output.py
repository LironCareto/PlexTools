"""Regression tests for normal maintenance output."""
import contextlib
import csv
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class MaintenanceOutputTests(unittest.TestCase):
    def run_preview(self, *flags, collisions=(), analyses=(), merge_plans=()):
        plan = lm.FolderPlan(Path("old"), Path("new"), "Example", 2000, 1, "Movies")
        library = lm.Library(1, "Movies", 1)
        output = io.StringIO()
        with patch.object(sys, "argv", ["maintainer", *flags]), \
             patch.object(lm, "load_config", return_value={"plex": {"database_folder": "db"}, "tools": {"library_maintainer": {"libraries": ["Movies"]}}}), \
             patch.object(lm, "configured_executable", return_value=None), \
             patch.object(lm, "open_readonly"), \
             patch.object(lm, "list_libraries", return_value=[library]), \
             patch.object(lm, "resolve_libraries", return_value=([library], [])), \
             patch.object(lm, "build_plans", return_value=([plan], [], [], [], 0)), \
             patch.object(lm, "validate_plans", return_value=([plan], [], list(collisions), 0)), \
             patch.object(lm, "analyze_collision_plans", return_value=list(analyses)), \
             patch.object(lm, "plan_collision_merges", return_value=(list(merge_plans), 0, 0)), \
             patch.object(lm, "split_suspicious_plans", side_effect=lambda plans, mode: (plans, [])), \
             contextlib.redirect_stdout(output):
            self.assertEqual(lm.main(), 0)
        return output.getvalue()

    def test_summary_default(self):
        output = self.run_preview()
        self.assertIn("Would rename", output)
        self.assertNotIn("[RENAME]", output)

    def test_verbose(self):
        self.assertIn("[RENAME]", self.run_preview("--verbose"))

    def test_report_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.log"
            output = self.run_preview("--log-file", str(path))
            self.assertNotIn("[RENAME]", output)
            self.assertIn("[RENAME]", path.read_text(encoding="utf-8"))
            self.assertIn("Summary", path.read_text(encoding="utf-8"))
            before = path.read_bytes()
            with patch.object(sys, "argv", ["maintainer", "--log-file", str(path)]), contextlib.redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(lm.main(), 2)
            self.assertIn("[FATAL] Could not create report", stderr.getvalue())
            self.assertEqual(path.read_bytes(), before)

    def test_report_with_collision_and_m3_diagnostics(self):
        for flags, kwargs, expected in [
            ([], {"collisions": ["collision detail"]}, "collision detail"),
            (["--analyze-collisions"], {"analyses": ["analysis detail"]}, "analysis detail"),
            (["--plan-collisions"], {"merge_plans": ["merge plan detail"]}, "merge plan detail"),
        ]:
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "report.log"
                output = self.run_preview(*flags, "--log-file", str(path), **kwargs)
                contents = path.read_text(encoding="utf-8")
                self.assertIn(expected, contents)
                self.assertIn("Summary", contents)
                self.assertIn("Detailed report:", output)

    def test_collision_without_report(self):
        output = self.run_preview(collisions=["collision detail"])
        self.assertNotIn("collision detail", output)
        self.assertIn("Summary", output)

    def test_rename_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preview.tsv"
            path.write_text("existing report", encoding="utf-8")
            output = self.run_preview("--rename-preview", str(path))
            reports = list(Path(tmp).glob("preview-*.tsv"))
            self.assertEqual(len(reports), 1)
            self.assertIn(f"Rename preview: {reports[0]}", output)
            with reports[0].open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle, delimiter="\t"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["Current name"], "old")
            self.assertEqual(rows[0]["Proposed name"], "new")
            self.assertEqual(path.read_text(encoding="utf-8"), "existing report")

    def test_preview_timestamp_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preview.tsv"
            plan = lm.FolderPlan(Path("old"), Path("new"), "Example", 2000, 1, "Movies")
            fixed = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
            with patch.object(lm, "datetime") as clock:
                clock.now.return_value = fixed
                first = lm.export_rename_preview(path, [plan], [])
                original = first.read_bytes()
                second = lm.export_rename_preview(path, [plan], [])
            self.assertNotEqual(first, second)
            self.assertEqual(first.read_bytes(), original)
            self.assertEqual(second.read_bytes(), original)
            self.assertFalse(path.exists())

    def test_rename_preview_rejects_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preview.tsv"
            with patch.object(sys, "argv", ["maintainer", "--rename-preview", str(path), "--write"]), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lm.main(), 2)
            self.assertFalse(path.exists())

    def test_category_filter_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preview.tsv"
            output = self.run_preview("--category", "cosmetic", "--rename-preview", str(path))
            self.assertIn("Selected proposals: 0", output)
            self.assertIn("no TSV created", output)
            self.assertIn("Summary", output)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            path.write_text("existing report", encoding="utf-8")
            output = self.run_preview("--category", "cosmetic", "--rename-preview", str(path))
            self.assertIn("no TSV created", output)
            self.assertIn("Summary", output)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            self.assertEqual(path.read_text(encoding="utf-8"), "existing report")

    def test_write_requires_explicit_safe_categories(self):
        for flags in (["--write"], ["--write", "--category", "unknown"],
                      ["--write", "--category", "root_file_move,cosmetic"]):
            with self.subTest(flags=flags), patch.object(sys, "argv", ["maintainer", *flags]), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lm.main(), 2)

    def test_technical_tags_write_is_enabled_but_other_categories_remain_blocked(self):
        self.assertIn("technical_tags", lm.WRITE_CATEGORIES)
        self.assertNotIn("technical_tags", lm.COSMETIC_CATEGORIES)
        self.assertEqual(lm.WRITE_CATEGORIES, lm.COSMETIC_CATEGORIES | {"technical_tags", "missing_year", "root_file_move"})
        for flags in (["--write", "--category", "technical_tags"],
                      ["--write", "--category", "technical_tags,cosmetic"]):
            with self.subTest(flags=flags), patch.object(sys, "argv", ["maintainer", *flags]), patch.object(lm, "load_config", side_effect=RuntimeError("config reached")):
                with self.assertRaisesRegex(RuntimeError, "config reached"):
                    lm.main()

    def test_missing_year_write_is_enabled(self):
        for flags in (["--write", "--category", "missing_year"],
                      ["--write", "--category", "missing_year,technical_tags,cosmetic"],
                      ["--write", "--category", "root_file_move"]):
            with self.subTest(flags=flags), patch.object(sys, "argv", ["maintainer", *flags]), patch.object(lm, "load_config", side_effect=RuntimeError("config reached")):
                with self.assertRaisesRegex(RuntimeError, "config reached"):
                    lm.main()
        for category in ("year_change", "title_change", "edition_detected", "root_file_move"):
            with self.subTest(category=category), patch.object(sys, "argv", ["maintainer", "--write", "--category", "missing_year," + category]), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lm.main(), 2)
