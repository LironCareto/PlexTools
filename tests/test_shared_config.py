"""Shared configuration contract tests using synthetic local files."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.config import DEFAULT_CONFIG, load_config


class SharedConfigTests(unittest.TestCase):
    def test_optional_json_object(self):
        self.assertEqual(DEFAULT_CONFIG, ROOT / "config.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.json"
            self.assertEqual(load_config(path), {})
            for value in ({}, {"tools": {"example": {"enabled": True}}, "label": "é"}):
                with self.subTest(value=value):
                    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
                    self.assertEqual(load_config(path), value)

    def test_invalid_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.json"
            for value in ("{", "[]", "null", "42", '"example"'):
                with self.subTest(value=value):
                    path.write_text(value, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_config(path)
