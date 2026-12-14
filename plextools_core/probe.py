"""Shared read-only ffprobe JSON acquisition.

Keep tool-specific analysis and file-selection policies in callers.
"""
import json
import subprocess
from pathlib import Path


class ProbeError(ValueError):
    """ffprobe failed or returned an invalid response."""


def probe_json(ffprobe: str, path: Path, *, timeout=None) -> dict:
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or f"ffprobe exited {result.returncode}"
        raise ProbeError(detail)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProbeError(f"invalid ffprobe JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ProbeError("unexpected ffprobe output: expected a JSON object")
    streams = data.get("streams", [])
    format_info = data.get("format", {})
    if not isinstance(streams, list) or not isinstance(format_info, dict):
        raise ProbeError("unexpected ffprobe output: invalid streams or format")
    if any(not isinstance(stream, dict) for stream in streams):
        raise ProbeError("unexpected ffprobe output: invalid stream")
    return {"path": path, "format": format_info, "streams": streams}
