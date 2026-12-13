"""Regression tests for normal maintenance output."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class MaintenanceOutputTests(unittest.TestCase):
    def run_preview(self, *flags):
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
             patch.object(lm, "validate_plans", return_value=([plan], [], [], 0)), \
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
