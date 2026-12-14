"""Reviewed root bundle integration using temporary synthetic media."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "tools" / "library_maintainer"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import plex_library_maintainer as lm
from plextools_core.review import ReviewDecision


class ReviewedRootExecutionTests(unittest.TestCase):
    def make_plan(self, root):
        source = root / "Example (2000).mkv"
        source.touch()
        (root / "Example (2000).eng.srt").touch()
        return lm.preflight_root_move(lm.RootFilePlan(
            source, root / "Example (2000)" / source.name, "Example", 2000, 1, "Movies"
        ))

    def test_reviewed_bundle_moves_exact_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = self.make_plan(Path(tmp))
            proposal = next(lm.maintenance_proposals((), [plan]))
            decision = ReviewDecision(proposal.proposal_id, True)
            log = io.StringIO()
            self.assertEqual(lm.execute_reviewed_root_plans([plan], [decision]), (proposal,))
            self.assertTrue(plan.source.exists())
            lm.execute_reviewed_root_plans([plan], [decision], write=True, log_handle=log, run_id="test")
            self.assertFalse(plan.source.exists())
            self.assertTrue(plan.target.exists())
            self.assertTrue(all(path.exists() for path in plan.companion_targets))
            self.assertIn("COMPLETED", log.getvalue())

    def test_changed_bundle_or_destination_blocks_writes(self):
        for change in ("companion", "destination"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                plan = self.make_plan(root)
                proposal = next(lm.maintenance_proposals((), [plan]))
                decision = ReviewDecision(proposal.proposal_id, True)
                if change == "companion":
                    (root / "Example (2000).spa.srt").touch()
                else:
                    plan.target.parent.mkdir()
                    plan.target.touch()
                log = io.StringIO()
                with self.assertRaises((ValueError, OSError)):
                    lm.execute_reviewed_root_plans([plan], [decision], write=True, log_handle=log, run_id="test")
                self.assertTrue(plan.source.exists())
                self.assertEqual(log.getvalue(), "")
