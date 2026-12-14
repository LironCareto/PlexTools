#!/usr/bin/env python3
"""Read-only catalogue compatibility check; output aggregate counts only."""
import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from plextools_core.config import DEFAULT_CONFIG, load_config
from plextools_core.database import open_readonly
from plextools_core.inventory import MOVIE, EPISODE, catalogue_parts, episode_parts, indexed_path_groups


def validate_catalogue(conn):
    libraries = conn.execute("SELECT id, section_type FROM library_sections").fetchall()
    movies = [row["id"] for row in libraries if row["section_type"] == 1]
    shows = [row["id"] for row in libraries if row["section_type"] == 2]
    movie_rows = catalogue_parts(conn, movies, metadata_types=(MOVIE,))
    episode_rows = catalogue_parts(conn, shows, metadata_types=(EPISODE,))
    hierarchy = episode_parts(conn, shows)
    if {r["part_id"] for r in episode_rows} != {r["part_id"] for r in hierarchy} or len(episode_rows) != len(hierarchy):
        raise ValueError("episode inventory mismatch")
    groups, missing = indexed_path_groups(hierarchy)
    return {
        "movie_libraries": len(movies),
        "series_libraries": len(shows),
        "movie_parts": len(movie_rows),
        "episode_parts": len(hierarchy),
        "complete_episode_parts": sum(r["hierarchy_status"] == "complete" for r in hierarchy),
        "incomplete_episode_parts": sum(r["hierarchy_status"] != "complete" for r in hierarchy),
        "shared_episode_paths": sum(len({r["metadata_id"] for r in rows}) > 1 for rows in groups.values()),
        "missing_episode_paths": len(missing),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--database-folder", type=Path)
    args = parser.parse_args()
    try:
        folder = args.database_folder
        if folder is None:
            folder = Path(load_config(args.config)["plex"]["database_folder"])
        conn = open_readonly(folder / "com.plexapp.plugins.library.db")
        try:
            conn.execute("BEGIN")
            counts = validate_catalogue(conn)
        finally:
            conn.close()
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
        print("Catalogue validation failed; inspect configuration and schema locally.", file=sys.stderr)
        return 2
    for name, count in counts.items():
        print(f"{name}: {count}")
    if not counts["episode_parts"]:
        print("No indexed episodes available; series compatibility remains unverified.")
        return 1
    print("Catalogue validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
