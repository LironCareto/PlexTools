"""Integration of explicit approval with real synthetic folder renames."""
import io
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "tools" / "library_maintainer"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import plex_library_maintainer as lm
from plextools_core.review import ReviewDecision


class ReviewedFolderExecutionTests(unittest.TestCase):
    def test_exact_approved_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "example (2000)"
            source.mkdir()
            (source / "sample.mkv").touch()
            plan = lm.FolderPlan(source, root / "Example (2000)", "Example", 2000, 1, "Movies")
            proposal = next(lm.maintenance_proposals([plan], ()))
            decision = ReviewDecision(proposal.proposal_id, True)
            log = io.StringIO()
            self.assertEqual(lm.execute_reviewed_folder_plans([plan], [decision]), (proposal,))
            self.assertTrue(source.exists())
            with self.assertRaises(ValueError):
                lm.execute_reviewed_folder_plans([plan], [decision], write=True)
            lm.execute_reviewed_folder_plans([plan], [decision], write=True, log_handle=log, run_id="test")
            self.assertFalse(source.exists())
            self.assertTrue((plan.target / "sample.mkv").exists())
            self.assertEqual([json.loads(line)["status"] for line in log.getvalue().splitlines()],
                             ["INTENT", "COMPLETED"])

    def test_stale_and_occupied_targets_are_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "example (2000)"
            source.mkdir()
            plan = lm.FolderPlan(source, root / "Example (2000)", "Example", 2000, 1, "Movies")
            proposal = next(lm.maintenance_proposals([plan], ()))
            decision = ReviewDecision(proposal.proposal_id, True)
            log = io.StringIO()
            changed = replace(plan, target=root / "Other (2000)")
            with self.assertRaises(ValueError):
                lm.execute_reviewed_folder_plans([changed], [decision], write=True, log_handle=log, run_id="test")
            plan.target.mkdir()
            with self.assertRaises(ValueError):
                lm.execute_reviewed_folder_plans([plan], [decision], write=True, log_handle=log, run_id="test")
            self.assertTrue(source.exists())
            self.assertEqual(log.getvalue(), "")
