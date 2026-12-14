"""Shared executable discovery for local media analysis tools."""
import os
import shutil
from pathlib import Path


def configured_executable(value, key: str):
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise ValueError(f"'{key}' in config must be a string")

    path = Path(value)
    if not path.is_file() or not os.access(path, os.X_OK):
        raise ValueError(f"Configured {key} is not an executable file: {path}")
    return str(path)


def find_media_tool(executable: str):
    found = shutil.which(executable)
    if found:
        return found

    candidates = [
        Path(f"/bin/{executable}"),
        Path(f"/usr/bin/{executable}"),
        Path(f"/usr/local/bin/{executable}"),
    ]
    candidates.extend(
        sorted(Path("/var/packages").glob(f"*/target/bin/{executable}"))
    )

    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def resolve_media_tool(config: dict, key: str, executable: str) -> str:
    media_tools = config.get("media_tools", {})
    if not isinstance(media_tools, dict):
        raise ValueError("'media_tools' in config must be a JSON object")

    configured = configured_executable(
        media_tools.get(key),
        f"media_tools.{key}",
    )
    if configured:
        return configured

    found = find_media_tool(executable)
    if found:
        return found

    raise ValueError(
        f"{executable} is required. Configure media_tools.{key} in config.json "
        f"or make {executable} available in PATH."
    )
