"""Synthetic tests for publication gate detection."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "privacy_gate", Path(__file__).resolve().parents[1] / "scripts" / "privacy_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class PrivacyGateTests(unittest.TestCase):
    def test_artifacts_and_paths(self):
        for path in ("config" + ".json", "reports/example.txt", "example" + ".db", ".env"):
            with self.subTest(path=path):
                self.assertIn("runtime artifact", gate.inspect(path, b"example"))
        self.assertIn("binary or oversized content", gate.inspect("example.txt", b"\0"))
        self.assertFalse(gate.inspect("config.example.json", b"{}"))

    def test_sensitive_content(self):
        for value, label in (
            ("192." + "168.0.1", "private IPv4 address"),
            ("/ho" + "me/example/file", "personal filesystem path"),
            ("-----BEGIN " + "PRIVATE KEY-----", "private key"),
            ("gh" + "p_" + "x" * 36, "credential token"),
            ("pass" + "word = " + repr("example-value"), "credential literal"),
        ):
            with self.subTest(label=label):
                self.assertIn(label, gate.inspect("example.txt", value.encode()))
        self.assertFalse(gate.inspect("example.txt", b"Generic documentation"))

    def test_private_rules(self):
        self.assertIn("private local rule", gate.inspect("example.txt", b"EXAMPLE-HOST", ("example-host",)))
        self.assertIn("private local rule", gate.inspect("example-host.txt", b"", ("example-host",)))
