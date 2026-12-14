"""Shared executable discovery contract tests."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core import media_tools as mt


class MediaToolTests(unittest.TestCase):
    def test_explicit_configuration(self):
        for value in (None, ""):
            with self.subTest(value=value):
                self.assertIsNone(mt.configured_executable(value, "example"))
        for value in (42, [], {}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    mt.configured_executable(value, "example")
        with patch.object(mt.Path, "is_file", return_value=True), patch.object(mt.os, "access", return_value=True), patch.object(mt.shutil, "which") as which:
            self.assertEqual(mt.resolve_media_tool({"media_tools": {"ffprobe_path": "example-tool"}}, "ffprobe_path", "ffprobe"), "example-tool")
            which.assert_not_called()
        with patch.object(mt.Path, "is_file", return_value=False):
            with self.assertRaises(ValueError):
                mt.configured_executable("missing-tool", "example")

    def test_discovery_and_missing_tool(self):
        with patch.object(mt.shutil, "which", return_value="example-tool"):
            self.assertEqual(mt.find_media_tool("ffprobe"), "example-tool")
        with patch.object(mt.shutil, "which", return_value=None), patch.object(mt.Path, "glob", return_value=[]), patch.object(mt.Path, "is_file", return_value=False):
            self.assertIsNone(mt.find_media_tool("ffmpeg"))
            with self.assertRaises(ValueError):
                mt.resolve_media_tool({}, "ffmpeg_path", "ffmpeg")
        with self.assertRaises(ValueError):
            mt.resolve_media_tool({"media_tools": []}, "ffmpeg_path", "ffmpeg")
