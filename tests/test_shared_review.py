"""Review decisions must bind to the exact proposed operations."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.planning import OperationProposal, PathChange
from plextools_core.review import ReviewDecision, approved_proposals


class SharedReviewTests(unittest.TestCase):
    def setUp(self):
        self.plan = OperationProposal(
            "RENAME", "cosmetic", 1, "Movies", "Example", 2000,
            PathChange(Path("example"), Path("Example")),
        )
        self.other = replace(self.plan, primary=PathChange(Path("sample"), Path("Sample")))

    def test_explicit_decisions_and_order(self):
        for decisions, expected in (
            ([], ()),
            ([ReviewDecision(self.plan.proposal_id, False)], ()),
            ([ReviewDecision(self.other.proposal_id, True)], (self.other,)),
            ([ReviewDecision(self.other.proposal_id, True),
              ReviewDecision(self.plan.proposal_id, True)], (self.plan, self.other)),
        ):
            with self.subTest(decisions=decisions):
                self.assertEqual(approved_proposals([self.plan, self.other], decisions), expected)

    def test_stale_and_ambiguous_decisions_are_blocked(self):
        decision = ReviewDecision(self.plan.proposal_id, True)
        changed = replace(self.plan, primary=replace(self.plan.primary, target=Path("Changed")))
        for proposals, decisions in (
            ([changed], [decision]),
            ([self.plan, self.plan], [decision]),
            ([self.plan], [decision, decision]),
            ([self.plan], [decision, ReviewDecision(self.plan.proposal_id, False)]),
        ):
            with self.subTest(proposals=proposals, decisions=decisions):
                with self.assertRaises(ValueError):
                    approved_proposals(proposals, decisions)
        for value in (None, 1, "true"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ReviewDecision(self.plan.proposal_id, value)
        with self.assertRaises(ValueError):
            ReviewDecision("invalid", True)
