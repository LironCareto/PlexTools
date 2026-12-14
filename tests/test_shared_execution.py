"""Safe execution contract tests with synthetic proposals and callbacks."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.execution import execute_reviewed
from plextools_core.planning import OperationProposal, PathChange
from plextools_core.review import ReviewDecision


class SharedExecutionTests(unittest.TestCase):
    def setUp(self):
        self.plan = OperationProposal("RENAME", "cosmetic", 1, "Movies", "Example", 2000,
                                      PathChange(Path("example"), Path("Example")))
        self.other = replace(self.plan, primary=PathChange(Path("sample"), Path("Sample")))
        self.decision = ReviewDecision(self.plan.proposal_id, True)
        self.refresh = Mock(side_effect=lambda p: p)
        self.execute = Mock()
        self.audit = Mock()

    def run_selection(self, proposals, decisions, write=False):
        return execute_reviewed(proposals, decisions, write=write, refresh=self.refresh,
                                execute=self.execute, audit=self.audit)

    def test_explicit_write_and_exact_selection(self):
        self.assertEqual(self.run_selection([self.plan, self.other], [self.decision]), (self.plan,))
        self.refresh.assert_not_called()
        self.execute.assert_not_called()
        self.audit.assert_not_called()
        self.run_selection([self.plan, self.other], [self.decision], True)
        self.execute.assert_called_once_with(self.plan)
        self.assertEqual(self.refresh.call_count, 2)
        self.assertEqual([c.args for c in self.audit.call_args_list],
                         [("INTENT", self.plan), ("COMPLETED", self.plan)])

    def test_stale_selection_and_audit_failure_block_writes(self):
        changed = replace(self.plan, primary=PathChange(Path("example"), Path("Changed")))
        self.refresh.side_effect = lambda p: changed
        with self.assertRaises(ValueError):
            self.run_selection([self.plan], [self.decision], True)
        self.execute.assert_not_called()
        self.refresh.side_effect = lambda p: p
        self.audit.side_effect = OSError("audit unavailable")
        with self.assertRaises(OSError):
            self.run_selection([self.plan], [self.decision], True)
        self.execute.assert_not_called()

    def test_preflight_all_and_stop_on_failure(self):
        decisions = [self.decision, ReviewDecision(self.other.proposal_id, True)]
        self.refresh.side_effect = [self.plan, None]
        with self.assertRaises(ValueError):
            self.run_selection([self.plan, self.other], decisions, True)
        self.execute.assert_not_called()
        self.refresh.side_effect = lambda p: p
        self.execute.side_effect = OSError("operation failed")
        with self.assertRaises(OSError):
            self.run_selection([self.plan, self.other], decisions, True)
        self.execute.assert_called_once_with(self.plan)
        self.assertEqual(self.audit.call_args.args, ("ERROR", self.plan))
