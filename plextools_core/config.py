"""Shared configuration loading for PlexTools.

Tool-specific validation remains in the individual tools.
"""
import json
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.json"


def load_config(config_path: Path) -> dict:
    """Load optional local JSON configuration, preserving existing CLI semantics."""
    if not config_path.is_file():
        return {}

    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read config file {config_path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError(f"Config file {config_path} must contain a JSON object")

    return data
