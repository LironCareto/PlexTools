"""Structured proposal identity and maintenance adapter regression tests."""
import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "tools" / "library_maintainer"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

from plextools_core.planning import OperationProposal, PathChange
import plex_library_maintainer as lm


class SharedPlanningTests(unittest.TestCase):
    def test_exact_immutable_proposal_identity(self):
        primary = PathChange(Path("example.mkv"), Path("Example (2000)/example.mkv"))
        companion = PathChange(Path("example.eng.srt"), Path("Example (2000)/example.eng.srt"))
        plan = OperationProposal("MOVE", "root_file_move", 1, "Movies", "Example", 2000, primary, (companion,))
        self.assertEqual(plan.proposal_id, replace(plan).proposal_id)
        self.assertEqual(len(plan.proposal_id), 64)
        self.assertEqual(plan.payload()["companions"][0]["target"], str(companion.target))
        for changed in (
            replace(plan, primary=replace(primary, target=Path("other/example.mkv"))),
            replace(plan, companions=()),
            replace(plan, library_id=2),
            replace(plan, category="other"),
        ):
            with self.subTest(changed=changed):
                self.assertNotEqual(plan.proposal_id, changed.proposal_id)
        with self.assertRaises(FrozenInstanceError):
            plan.title = "Other"
        with self.assertRaises(FrozenInstanceError):
            plan.primary.target = Path("other")
        for changes in ({"companions": (primary,)}, {"primary": PathChange(primary.source, primary.source)},
                        {"operation": "DELETE"}, {"operation": "RENAME"}):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    replace(plan, **changes)

    def test_existing_maintenance_plans_keep_exact_paths(self):
        folder = lm.FolderPlan(Path("example"), Path("Example (2000)"), "Example", 2000, 1, "Movies")
        move = lm.RootFilePlan(Path("sample.mkv"), Path("Sample (2001)/sample.mkv"),
                               "Sample", 2001, 1, "Movies",
                               (Path("sample.eng.srt"),), (Path("Sample (2001)/sample.eng.srt"),))
        rename, root = lm.maintenance_proposals([folder], [move])
        self.assertEqual(rename.primary, PathChange(folder.source, folder.target))
        self.assertEqual(root.primary, PathChange(move.source, move.target))
        self.assertEqual(root.companions, (PathChange(move.companions[0], move.companion_targets[0]),))
        with self.assertRaises(ValueError):
            tuple(lm.maintenance_proposals([], [replace(move, companion_targets=())]))
