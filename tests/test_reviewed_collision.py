"""Approval-bound collision integration with synthetic local files."""
import contextlib
import io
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
from plextools_core.review import ReviewDecision


class ReviewedCollisionTests(unittest.TestCase):
    def make_plans(self, root):
        library = root / "Movies"
        library.mkdir()
        target = library / "Example (2000)"
        first = library / "Example (2000) 1080p"
        second = library / "Example (2000) 720p"
        for folder in (first, second):
            folder.mkdir()
            (folder / "example.mkv").write_bytes(b"synthetic")
        return [lm.FolderPlan(folder, target, "Example", 2000, 1, "Movies")
                for folder in (first, second)]

    def test_exact_collision_approval_and_real_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plans = self.make_plans(root)
            proposal = lm.collision_proposal(lm.build_collision_execution_plan(plans, str(plans[0].target)))
            decision = ReviewDecision(proposal.proposal_id, True)
            log = io.StringIO()
            self.assertEqual(lm.execute_reviewed_collision(plans, proposal, [decision]), (proposal,))
            self.assertTrue(all(plan.source.exists() for plan in plans))
            audit = root / "audit.txt"
            def create_log():
                return audit, audit.open("x", encoding="utf-8"), "test"
            with patch.object(lm, "create_rename_log", side_effect=create_log), contextlib.redirect_stdout(io.StringIO()):
                lm.execute_reviewed_collision(plans, proposal, [decision], write=True, log_handle=log, run_id="test")
            self.assertFalse(any(plan.source.exists() for plan in plans))
            self.assertEqual(len(list(plans[0].target.glob("*.mkv"))), 2)
            self.assertIn("COMPLETED", log.getvalue())

    def test_inventory_change_invalidates_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            plans = self.make_plans(Path(tmp))
            proposal = lm.collision_proposal(lm.build_collision_execution_plan(plans, str(plans[0].target)))
            decision = ReviewDecision(proposal.proposal_id, True)
            (plans[0].source / "example.mkv").write_bytes(b"changed")
            log = io.StringIO()
            with patch.object(lm, "execute_collision_execution_plan") as execute:
                with self.assertRaises(ValueError):
                    lm.execute_reviewed_collision(plans, proposal, [decision], write=True, log_handle=log, run_id="test")
                execute.assert_not_called()
            self.assertEqual(log.getvalue(), "")
