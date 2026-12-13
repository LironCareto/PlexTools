"""Root move companion and safety tests using temporary files."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "library_maintainer"))
import plex_library_maintainer as lm


class RootMoveTests(unittest.TestCase):
    def test_companions_and_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "Example (2000).mkv"
            names = ["Example (2000).eng.srt", "Example (2000).spa.forced.srt", "Example (2000).nfo"]
            for name in [video.name, *names, "Unrelated.srt"]:
                (root / name).touch()
            plan = lm.RootFilePlan(video, root / "Example (2000)" / video.name, "Example", 2000, 1, "Movies")
            ready, review = lm.prepare_root_moves([plan], [])
            self.assertFalse(review)
            self.assertEqual(len(ready[0].companions), 3)
            log = io.StringIO()
            lm.execute_root_move(ready[0], log, "test")
            self.assertEqual({p.name for p in plan.target.parent.iterdir()}, set(names + [video.name]))
            self.assertTrue((root / "Unrelated.srt").exists())
            rows = [json.loads(line) for line in log.getvalue().splitlines()]
            self.assertEqual(sum(r["status"] == "MOVED" for r in rows), 4)

    def test_blockers(self):
        for extra in ("Example (2000).eng.mkv", "Example (2000).extra.txt", "Subs", "destination"):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                video = root / "Example (2000).mkv"
                video.touch()
                (root / "Example (2000).eng.srt").touch()
                plan = lm.RootFilePlan(video, root / "Example (2000)" / video.name, "Example", 2000, 1, "Movies")
                if extra == "destination":
                    plan.target.parent.mkdir()
                elif extra == "Subs":
                    (root / extra).mkdir()
                else:
                    (root / extra).touch()
                ready, review = lm.prepare_root_moves([plan], [])
                self.assertFalse(ready)
                self.assertTrue(review)

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "Example.mkv"
            subtitle = root / "Example.eng.srt"
            video.touch()
            subtitle.touch()
            plan = lm.RootFilePlan(video, root / "Example (2000)" / video.name, "Example", 2000, 1, "Movies")
            plan = lm.preflight_root_move(plan)
            real_rename = lm.os.rename
            def fail_video(source, target):
                if source == video:
                    raise OSError("simulated failure")
                real_rename(source, target)
            log = io.StringIO()
            with patch.object(lm.os, "rename", side_effect=fail_video):
                with self.assertRaises(OSError):
                    lm.execute_root_move(plan, log, "test")
            self.assertTrue(video.exists())
            self.assertTrue(subtitle.exists())
            self.assertFalse(plan.target.parent.exists())
            self.assertIn("ROLLED_BACK", log.getvalue())
