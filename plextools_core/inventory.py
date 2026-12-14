"""Read-only catalogue inventory for movies and television episodes.

Preserve metadata, version and part identifiers separately. A catalogue part
is not necessarily a distinct physical file. Filesystem discovery is separate.
"""
from __future__ import annotations

import sqlite3

MOVIE = 1
SHOW = 2
SEASON = 3
EPISODE = 4


def catalogue_parts(
    conn: sqlite3.Connection,
    library_ids: list[int],
    *,
    metadata_types: tuple[int, ...] = (MOVIE, EPISODE),
    version_order: bool = False,
) -> list[sqlite3.Row]:
    """Return indexed parts for the selected libraries and metadata types.

    Raw paths are retained for subsequent local path mapping. Episode identity
    is the metadata ID, not the episode title. Series/season hierarchy can be
    enriched separately; no movie-specific naming rules are applied here.
    """
    if not library_ids or not metadata_types:
        return []

    libraries = ",".join("?" for _ in library_ids)
    types = ",".join("?" for _ in metadata_types)
    order = "media.id, parts.id" if version_order else "parts.id"
    return conn.execute(
        f"""
        SELECT
            metadata.library_section_id,
            metadata.id AS metadata_id,
            metadata.metadata_type,
            metadata.title,
            metadata.year,
            media.id AS media_id,
            parts.id AS part_id,
            parts.file
        FROM metadata_items AS metadata
        INNER JOIN media_items AS media
            ON media.metadata_item_id = metadata.id
        INNER JOIN media_parts AS parts
            ON parts.media_item_id = media.id
        WHERE metadata.library_section_id IN ({libraries})
          AND metadata.metadata_type IN ({types})
        ORDER BY metadata.library_section_id, metadata.id, {order}
        """,
        [*library_ids, *metadata_types],
    ).fetchall()


def episode_parts(conn: sqlite3.Connection, library_ids: list[int]) -> list[sqlite3.Row]:
    """Return indexed episode parts with validated, same-library hierarchy.

    Keep orphaned episodes and distinguish missing or invalid ancestors rather
    than guessing a series from its title or physical path. Specials (season
    zero) are ordinary seasons. Multiple episodes may share one physical file.
    """
    if not library_ids:
        return []
    libraries = ",".join("?" for _ in library_ids)
    return conn.execute(
        f"""
        SELECT
            episode.library_section_id,
            episode.id AS metadata_id,
            episode.title,
            episode.year,
            episode."index" AS episode_number,
            episode.parent_id AS declared_season_id,
            season.id AS season_id,
            season.title AS season_title,
            season."index" AS season_number,
            season.parent_id AS declared_show_id,
            series.id AS show_id,
            series.title AS show_title,
            series.year AS show_year,
            media.id AS media_id,
            parts.id AS part_id,
            parts.file,
            CASE
                WHEN season.id IS NULL THEN 'missing_or_invalid_season'
                WHEN series.id IS NULL THEN 'missing_or_invalid_show'
                ELSE 'complete'
            END AS hierarchy_status
        FROM metadata_items AS episode
        JOIN media_items AS media ON media.metadata_item_id = episode.id
        JOIN media_parts AS parts ON parts.media_item_id = media.id
        LEFT JOIN metadata_items AS season
            ON season.id = episode.parent_id
           AND season.metadata_type = ?
           AND season.library_section_id = episode.library_section_id
        LEFT JOIN metadata_items AS series
            ON series.id = season.parent_id
           AND series.metadata_type = ?
           AND series.library_section_id = episode.library_section_id
        WHERE episode.metadata_type = ?
          AND episode.library_section_id IN ({libraries})
        ORDER BY episode.library_section_id, series.id, season."index",
                 season.id, episode."index", episode.id, media.id, parts.id
        """,
        [SEASON, SHOW, EPISODE, *library_ids],
    ).fetchall()


def indexed_path_groups(rows):
    """Group catalogue references by exact nonempty path, without losing IDs.

    This is not a physical-file identity test: aliases, hardlinks and local
    path mappings require separate filesystem checks. Missing paths are
    returned separately, never grouped as if they were a single file.
    """
    groups = {}
    missing = []
    for row in rows:
        path = row["file"]
        if not isinstance(path, str) or not path.strip():
            missing.append(row)
        else:
            groups.setdefault(path, []).append(row)
    return groups, missing
