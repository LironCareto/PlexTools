"""Exercise actual Git hooks in disposable repositories, without network access."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("git") and os.name == "posix", "requires Git and POSIX hooks")
class PublicationHookTests(unittest.TestCase):
    def setUp(self):
        # A system temporary directory can be mounted noexec. Probe actual
        # execution, not just permission bits, before selecting a location.
        candidates = [os.environ.get("PLEXTOOLS_TEST_TMPDIR"), tempfile.gettempdir(),
                      str(Path.home()), str(ROOT)]
        directory = None
        for base in dict.fromkeys(filter(None, candidates)):
            candidate = None
            try:
                candidate = tempfile.TemporaryDirectory(prefix="hook-test-", dir=base)
                probe = Path(candidate.name) / "probe"
                probe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
                probe.chmod(0o700)
                if subprocess.run([str(probe)], capture_output=True).returncode == 0:
                    directory = candidate
                    break
            except OSError:
                pass
            finally:
                if candidate is not None and candidate is not directory:
                    candidate.cleanup()
        self.assertIsNotNone(directory, "No executable temporary location; set PLEXTOOLS_TEST_TMPDIR")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.remote = self.root / "remote"
        self.git("init", "-q")
        self.git("config", "user.name", "Example Author")
        self.git("config", "user.email", "example@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        shutil.copytree(ROOT / ".githooks", self.repo / ".githooks")
        for name in ("pre-commit", "commit-msg", "pre-push"):
            hook = self.repo / ".githooks" / name
            hook.chmod(0o755)
            self.assertTrue(os.access(hook, os.X_OK), "test hook is not executable")
        (self.repo / "scripts").mkdir()
        shutil.copy2(ROOT / "scripts" / "privacy_gate.py", self.repo / "scripts" / "privacy_gate.py")
        (self.repo / "tests").mkdir()
        self.git("config", "core.hooksPath", ".githooks")
        (self.repo / "example.txt").write_text("initial", encoding="utf-8")
        self.git("add", "example.txt")
        self.git("commit", "-qm", "Initial example")
        self.git("init", "--bare", "-q", str(self.remote))
        self.git("remote", "add", "origin", str(self.remote))
        self.git("push", "-q", "origin", "HEAD:refs/heads/example")

    def git(self, *args, check=True):
        # Do not inherit repository/index overrides from an enclosing Git hook.
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        result = subprocess.run(["git", *args], cwd=self.repo, env=env,
                                capture_output=True, text=True)
        if check:
            self.assertEqual(result.returncode, 0, "synthetic Git command failed")
        return result

    def test_staged_content_and_commit_message_are_blocked(self):
        denied = "example-private-marker"
        (self.repo / ".git" / "privacy-deny.txt").write_text(denied, encoding="utf-8")
        path = self.repo / "example.txt"
        path.write_text(denied, encoding="utf-8")
        self.git("add", "example.txt")
        path.write_text("clean working tree content", encoding="utf-8")
        result = self.git("commit", "-qm", "Example", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("private local rule", result.stderr)
        self.assertNotIn(denied, result.stderr + result.stdout)
        self.git("add", "example.txt")
        result = self.git("commit", "-qm", denied, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("private local rule", result.stderr)
        self.assertNotIn(denied, result.stderr + result.stdout)
        self.git("commit", "-qm", "Clean example")

    def test_push_blocks_intermediate_commit_even_after_removal(self):
        denied = "example-private-marker"
        (self.repo / ".git" / "privacy-deny.txt").write_text(denied, encoding="utf-8")
        path = self.repo / "example.txt"
        path.write_text(denied, encoding="utf-8")
        self.git("add", "example.txt")
        self.git("commit", "--no-verify", "-qm", "Intermediate example")
        path.write_text("clean again", encoding="utf-8")
        self.git("add", "example.txt")
        self.git("commit", "-qm", "Remove intermediate content")
        result = self.git("push", "-q", "origin", "HEAD:refs/heads/example", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("private local rule", result.stderr)
        self.assertNotIn(denied, result.stderr + result.stdout)
        remote_tip = self.git("ls-remote", "origin", "refs/heads/example").stdout.split()[0]
        self.assertEqual(remote_tip, self.git("rev-parse", "HEAD~2").stdout.strip())
