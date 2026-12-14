"""Shared exclusive report creation and JSON-lines audit writing."""
import json
from pathlib import Path


def open_unique_report(path: Path, stamp: str, *, encoding="utf-8", newline=None):
    """Create a timestamped output exclusively; never overwrite existing files."""
    index = 0
    while True:
        run_id = stamp if index == 0 else f"{stamp}-{index}"
        output = path.with_name(f"{path.stem}-{run_id}{path.suffix}")
        try:
            return output, output.open("x", encoding=encoding, newline=newline), run_id
        except FileExistsError:
            index += 1


def write_audit_record(handle, record):
    """Write and flush one complete JSON-lines record; propagate write failures."""
    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    handle.flush()
