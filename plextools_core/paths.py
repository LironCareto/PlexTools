"""Translate catalogue paths to local filesystem paths."""
from __future__ import annotations

import argparse
from pathlib import Path


def parse_path_map(value: str) -> tuple[str, str]:
    """Parse FROM=TO used to translate Plex-visible paths to host paths."""
    if "=" not in value:
        raise argparse.ArgumentTypeError("path mapping must have the form FROM=TO")

    source, target = value.split("=", 1)
    source = source.rstrip("/\\")
    target = target.rstrip("/\\")

    if not source or not target:
        raise argparse.ArgumentTypeError("path mapping must have the form FROM=TO")

    return source, target


def config_path_maps(config: dict) -> list[tuple[str, str]]:
    """Read path mappings from config.json."""
    raw = config.get("path_maps", [])
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("'path_maps' in config must be a JSON array")

    mappings: list[tuple[str, str]] = []
    for item in raw:
        if not isinstance(item, str):
            raise ValueError("Each 'path_maps' entry must be a string in FROM=TO form")
        try:
            mappings.append(parse_path_map(item))
        except argparse.ArgumentTypeError as exc:
            raise ValueError(f"Invalid path mapping in config: {item!r}") from exc

    return mappings


def apply_path_maps(path: str, mappings: list[tuple[str, str]]) -> Path:
    """Apply the first matching Plex-path to local-path mapping."""
    for source, target in mappings:
        if path == source:
            return Path(target)

        for separator in ("/", "\\"):
            prefix = source + separator
            if path.startswith(prefix):
                remainder = path[len(source) :].lstrip("/\\")
                return Path(target) / Path(remainder)

    return Path(path)
