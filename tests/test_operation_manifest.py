"""Operation manifest CLI review regression tests."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "tools" / "library_maintainer"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import plex_library_maintainer as lm


class OperationManifestTests(unittest.TestCase):
    def test_manifest_defaults_and_exact_approval(self):
        plan = lm.FolderPlan(Path("example (2000)"), Path("Example (2000)"), "Example", 2000, 1, "Movies")
        proposals = list(lm.maintenance_proposals([plan], []))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.json"
            lm.export_operation_review(path, proposals)
            self.assertEqual(lm.load_operation_review(path, proposals), [])
            with self.assertRaises(FileExistsError):
                lm.export_operation_review(path, proposals)
            data = json.loads(path.read_text(encoding="utf-8"))
            data["proposals"][0]["approved"] = True
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(lm.load_operation_review(path, proposals)[0].proposal_id, proposals[0].proposal_id)
            data["proposals"][0]["proposal"]["title"] = "Changed"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                lm.load_operation_review(path, proposals)

    def test_cli_export_and_read_only_apply(self):
        plan = lm.FolderPlan(Path("example (2000)"), Path("Example (2000)"), "Example", 2000, 1, "Movies")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.json"
            parser = lm.build_parser()
            args = parser.parse_args(["--export-operations", str(path)])
            self.assertEqual(lm.run_operation_review(args, [plan], [], [plan], lambda *a: None), 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            data["proposals"][0]["approved"] = True
            path.write_text(json.dumps(data), encoding="utf-8")
            args = parser.parse_args(["--apply-operations", str(path)])
            with patch.object(lm, "create_rename_log") as audit:
                self.assertEqual(lm.run_operation_review(args, [plan], [], [plan], lambda *a: None), 0)
                audit.assert_not_called()
