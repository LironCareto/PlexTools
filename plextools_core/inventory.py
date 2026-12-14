"""Read-only catalogue inventory for movies and television episodes.

Preserve metadata, version and part identifiers separately. A catalogue part
is not necessarily a distinct physical file. Filesystem discovery is separate.
"""
from __future__ import annotations

import sqlite3

MOVIE = 1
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
