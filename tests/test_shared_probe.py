"""Shared ffprobe acquisition tests; no real media or external binaries."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core import probe


class SharedProbeTests(unittest.TestCase):
    def test_valid_json_and_readonly_command(self):
        path = Path("example.mkv")
        data = {"format": {"duration": "12.5"}, "streams": [{"codec_type": "audio"}]}
        with patch.object(probe.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(data), "")) as run:
            self.assertEqual(probe.probe_json("ffprobe", path, timeout=60), dict(data, path=path))
            run.assert_called_once_with(
                ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60, check=False,
            )

    def test_failed_or_invalid_output(self):
        for code, output, error in (
            (1, "", "example failure"),
            (0, "{", ""),
            (0, "[]", ""),
            (0, '{"streams": {}}', ""),
            (0, '{"format": null}', ""),
            (0, '{"streams": [1]}', ""),
        ):
            with self.subTest(code=code, output=output):
                with patch.object(probe.subprocess, "run", return_value=subprocess.CompletedProcess([], code, output, error)):
                    with self.assertRaises(probe.ProbeError):
                        probe.probe_json("ffprobe", Path("example.mkv"))
        for exc in (OSError("example"), subprocess.TimeoutExpired("ffprobe", 60)):
            with self.subTest(error=type(exc).__name__):
                with patch.object(probe.subprocess, "run", side_effect=exc):
                    with self.assertRaises(type(exc)):
                        probe.probe_json("ffprobe", Path("example.mkv"), timeout=60)
