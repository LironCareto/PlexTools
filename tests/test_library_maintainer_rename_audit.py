"""Regression tests for per-run rename audit logs."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class RenameAuditTests(unittest.TestCase):
    def test_runs_never_overwrite_even_with_identical_timestamp(self):
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                Path("logs").mkdir()
                legacy = Path("logs/renames.log")
                legacy.write_text("legacy history\n", encoding="utf-8")
                plan = lm.FolderPlan(Path("old"), Path("new"), "Example", 2000, 1, "Movies")
                fixed = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
                with patch.object(lm, "datetime") as clock:
                    clock.now.return_value = fixed
                    first, handle, first_id = lm.create_rename_log()
                    with handle:
                        lm.write_rename_log(handle, first_id, "RENAMED", plan)
                    original = first.read_bytes()
                    second, handle, second_id = lm.create_rename_log()
                    with handle:
                        lm.write_rename_log(handle, second_id, "ERROR", plan, error=OSError("test"))
                self.assertNotEqual(first, second)
                self.assertNotEqual(first_id, second_id)
                self.assertEqual(first.read_bytes(), original)
                self.assertEqual(legacy.read_text(encoding="utf-8"), "legacy history\n")
                for path, run_id, status in [(first, first_id, "RENAMED"), (second, second_id, "ERROR")]:
                    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
                    self.assertEqual([r["status"] for r in rows], ["START", status])
                    self.assertTrue(all(r["run_id"] == run_id for r in rows))
            finally:
                os.chdir(previous)
