"""Shared reporting and audit safety tests."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plextools_core.reporting import open_unique_report, write_audit_record


class SharedReportingTests(unittest.TestCase):
    def test_exclusive_report_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.txt"
            path.write_text("original", encoding="utf-8")
            for index in range(2):
                output, handle, run_id = open_unique_report(path, "stamp")
                with handle:
                    handle.write(str(index))
                self.assertEqual(run_id, "stamp" if index == 0 else "stamp-1")
                self.assertEqual(output.read_text(encoding="utf-8"), str(index))
            self.assertEqual(path.read_text(encoding="utf-8"), "original")
            self.assertEqual((path.parent / "example-stamp.txt").read_text(encoding="utf-8"), "0")

    def test_audit_record_flush_and_failure(self):
        class AuditBuffer(io.StringIO):
            flushed = False

            def flush(self):
                self.flushed = True
                super().flush()

        handle = AuditBuffer()
        record = {"status": "EXAMPLE", "title": "Café"}
        write_audit_record(handle, record)
        self.assertTrue(handle.flushed)
        self.assertEqual(json.loads(handle.getvalue()), record)
        self.assertTrue(handle.getvalue().endswith("\n"))
        handle.close()
        with self.assertRaises(ValueError):
            write_audit_record(handle, record)
