# PlexLibraryMaintainer

Conservative maintenance tools for Plex libraries.

The first tool in this repository normalizes **movie folder names** from Plex's own metadata. Instead of trying to reverse existing names with fuzzy rules, it asks Plex what the movie is and uses the canonical title and year that Plex already knows when a year is available.

Example:

```text
Before:
Example Movie/
└── video.mkv

After:
Example Movie (2016)/
└── video.mkv
```

Existing movie folders are normalized in place. Plex-indexed movie files found directly in a library root can also be placed into their canonical movie folder. Movie filenames themselves are preserved unless a filename collision requires a numbered suffix.

## Safety model

PlexLibraryMaintainer is deliberately conservative:

- Plex's SQLite database is opened with `mode=ro`.
- `PRAGMA query_only = ON` adds a second read-only safeguard.
- Dry-run is the default.
- No folder is renamed unless `--write` is explicitly supplied.
- Only the **first directory immediately below a selected library root** is ever considered for renaming.
- Files and nested folders inside existing movie folders are never renamed or moved by M1.
- Library roots are never renamed.
- M2 can move a Plex-indexed movie file that lives directly in the library root into its canonical movie folder.
- If that canonical folder already exists, M2 reuses it.
- Existing files are never overwritten. If the same filename already exists in the target folder, M2 uses the first free numbered name such as `video (1).mkv`, then `video (2).mkv`.
- Destination folders are never merged by the M1 folder-renaming operation.
- A trailing Plex-style `{edition-...}` marker already present in the source
  folder is preserved literally in the target name.
- M1 and M2 replace `:` with `.`, remove `?` and `¿`, and collapse surplus spaces.
- Other unsafe DSM/SMB target names are skipped rather than guessed or rewritten.
- Proposed renames with an extremely weak textual relationship between the current
  folder name and Plex title are reported as `[SUSPICIOUS]` and skipped.
- Ambiguous folders are skipped and reported for review.
- Only Plex libraries of type **movie** are eligible for folder normalization.
- Machine-specific paths and library choices live in the shared repository-root `config.json`, which is ignored by Git.

The script changes the filesystem only when `--write` is used. It never writes to Plex's databases.

## Requirements

- Python 3.8+
- No third-party Python packages

## Configuration

PlexLibraryMaintainer uses the shared `config.json` in the PlexTools repository root. Create it from the root example:

```bash
cp config.example.json config.json
```

Relevant settings are:

```json
{
  "plex": {
    "database_folder": "/path/to/Plex Media Server/Plug-in Support/Databases",
    "path_maps": [
      "/plex/media=/local/media"
    ]
  },
  "media_tools": {
    "ffprobe_path": "",
    "ffmpeg_path": ""
  },
  "tools": {
    "library_maintainer": {
      "libraries": [
        "Movies"
      ]
    }
  }
}
```

`config.json` is ignored by Git and should remain local. Library entries may be exact Plex library names or numeric library IDs. Command-line `--library` values override the configured list. If Plex and the script see the same filesystem paths, `plex.path_maps` can be an empty array. The media-tool executable paths are optional; leave them empty to use automatic discovery.

`--config` can still point to an alternate file using the same structure.

## Usage

### List Plex libraries

```bash
python3 plex_library_maintainer.py --list-libraries
```

Example:

```text
ID   Type          Name
1    movie         Movies
2    unsupported   TV Shows
3    movie         Documentaries
```

### Dry-run

With libraries configured in `config.json`:

```bash
python3 plex_library_maintainer.py
```

Or select libraries explicitly:

```bash
python3 plex_library_maintainer.py \
  --library "Movies" \
  --library "Documentaries"
```

A dry-run prints a summary by default and changes nothing. Use `--verbose` to
display every proposal and diagnostic, or `--log-file FILE` to save the complete
maintenance report while keeping the console concise. Both flags can be combined.

```bash
python3 plex_library_maintainer.py --verbose
python3 plex_library_maintainer.py --log-file maintenance.log
```

The report must be a new file; existing files are never overwritten.
Explicit collision diagnostics and duplicate reports retain their existing
console output. The new report option applies to M1/M2 and M3 diagnostic
runs, not duplicate reports or collision execution. The mandatory write audit
log remains separate and unchanged.

### M1 folder-selection rule

M1 deliberately operates only on an existing top-level movie folder: the first
directory immediately below the Plex library root.

For example, if Plex reports:

```text
/library/Movies/Example Movie/CD1/video-part1.mkv
/library/Movies/Example Movie/CD2/video-part2.mkv
```

both media files map to the single source folder:

```text
/library/Movies/Example Movie/
```

Only that folder may be renamed. `CD1`, `CD2`, the video files, subtitles, and
anything else below it are left untouched.

Movie files that Plex indexes directly in the library root are handled separately by M2. M1 still never treats the library root itself as a movie folder.

### Apply changes

Only after reviewing the dry-run:

```bash
python3 plex_library_maintainer.py --write
```

This applies both safe M1 folder renames and safe M2 root-file moves.

Each write run creates its own mandatory JSON Lines audit log:

```text
logs/renames-YYYYMMDD-HHMMSS-microseconds.log
```

Files are created exclusively (never truncated or overwritten); a numeric suffix
is added if a name already exists. Existing legacy `logs/renames.log` files
are preserved unchanged. Each run begins with a `START` record with a unique
`run_id`. Every operation records its own timestamp, run ID, source and target,
library, title and year. Failed operations are recorded as `ERROR` entries.

Entries are flushed immediately. If a new audit log cannot be created or its
header cannot be written, the tool refuses to perform the write operation.
The `*.log` pattern is ignored by Git; keep audit logs private.

The filesystem operation performed in M1 is renaming the movie's first directory immediately below the selected library root to the Plex title, adding the year when Plex provides one:

```text
<Plex title> (<Plex year>)
<Plex title>
```

Before building that folder name, M1 and M2 apply only these explicit conventions:

```text
:  -> .
?  -> (removed)
¿  -> (removed)
```

For example, `Example: Subtitle (2016)` becomes
`Example. Subtitle (2016)`. Colon separators adjacent to periods are normalized to a single period, spaces before periods are removed, and surplus spaces and leading/trailing whitespace are trimmed. Existing ellipses not adjacent to a colon are preserved. M1 does not invent substitutions for other
problematic characters.

Existing trailing edition markers are part of the folder identity and are kept
exactly as written:

```text
Example Movie (2016) {edition-Director's Cut}
-> Example Movie (2016) {edition-Director's Cut}

Example Movie - old folder (2016) {edition-Special Edition}
-> Example Movie (2016) {edition-Special Edition}
```

M1 does not infer edition names from Plex metadata. It only preserves a
well-formed trailing `{edition-...}` marker that already exists. A malformed or
non-trailing edition marker is reported as `[REVIEW]` and skipped.

For example:

```text
Example Movie - old folder/
```

becomes:

```text
Example Movie (2016)/
```

while files inside remain untouched.

### M2 root-file organization

When Plex indexes a movie file that is directly in a selected movie library root, M2 plans a move into the same canonical folder format used by M1. If Plex has no year, the folder uses the title only:

```text
/library/Movies/video.mkv
-> /library/Movies/Example Movie (2016)/video.mkv

/library/Movies/another-video.mkv
-> /library/Movies/Example Documentary/another-video.mkv
```

If the canonical folder already exists, it is reused rather than treated as a collision.

If the target folder already contains a file with the same name, M2 never overwrites it. The moved file receives the first free numbered suffix before the extension:

```text
video.mkv
video (1).mkv
video (2).mkv
```

M2 moves only the Plex-indexed movie file itself. It does not guess which unrelated files in the library root might be sidecars. Unsafe or suspicious metadata cases are skipped for review, just as with M1.

Dry-run output uses `[MOVE]`; successful write-mode operations are recorded as `MOVED` in the same cumulative audit history.

### Override the database location

```bash
python3 plex_library_maintainer.py \
  --database-folder "/path/to/Databases"
```

### Override path mappings

```bash
python3 plex_library_maintainer.py \
  --path-map "/plex/media=/local/media"
```

Command-line path mappings replace mappings from `config.json`.

## What is skipped

The tool refuses to guess when a rename is not clearly safe. Examples include:

- Plex metadata without a title. A missing year is allowed; the canonical folder uses only the title.
- A selected library that is not a movie library.
- A media path that is not contained by any configured root for its Plex library.
- A missing or inaccessible source folder.
- A symlinked movie folder.
- A malformed or non-trailing `{edition-...}` marker that M1 cannot preserve
  without interpretation.
- One source folder associated with more than one Plex title/year.
- Two source folders that would normalize to the same destination.
- A destination folder that already exists.
- A target name that remains unsafe after the explicit `:` → `.` and
  removal of `?` and `¿`. When no year is available, trailing spaces and
  dots are removed from the Plex title because they would become the final
  character of the folder name. Remaining path separators/reserved characters,
  control characters, DSM-reserved `._` prefixes, and unsafe trailing
  space/dot cases are rejected.
- A proposed rename whose current folder name and Plex title have no whole-title
  containment, no shared meaningful token, and low normalized character
  similarity. This check is only a safety veto: it never guesses or changes a
  title.

These cases are reported instead of being modified.

For reporting, these categories are kept separate:

- `[MOVE]`: M2 proposes moving a Plex-indexed movie file from the library root
  into its canonical movie folder.
- `[UNSAFE NAME]`: Plex's title would produce a target that M1 refuses to
  create after the explicit title normalization rules.
- `[SUSPICIOUS]`: Plex metadata may be correct, translated, transliterated, or
  simply wrong, but the current folder and Plex title are too dissimilar for M1
  to rename automatically.
- `[REVIEW]`: something is genuinely ambiguous and needs inspection.
- `[COLLISION]`: two or more source folders want the same canonical target, or
  a target folder already exists. Collisions are reported once per target and
  list every source folder involved. M1 never chooses a winner or merges them.

The summary reports planned and completed folder renames and root-file moves separately, alongside `Unsafe names`, `Suspicious matches`, `Needs review`, and `Collision groups`.

## Plex after a rename

Renaming a movie folder changes its filesystem path. Plex may temporarily show the old path as unavailable until it detects or scans the changed files. Run a normal Plex library scan after applying folder renames.

## What this does not do

- It does not rename movie files.
- It does not rename subtitle files.
- It does not move files between existing movie folders. M2 only moves Plex-indexed movie files that are directly in a selected library root into their canonical movie folder.
- It does not merge folders.
- It does not use fuzzy title parsing to choose or rewrite titles. A conservative
  text-similarity check is used only to veto suspicious renames.
- It does not call TMDB, IMDb, or any external metadata service.
- It does not modify Plex metadata or Plex databases.
- It does not normalize TV show or music libraries.

## License

MIT. See [LICENSE](LICENSE).

---

Plex is a trademark of Plex, Inc. This project is not affiliated with or endorsed by Plex.

## Experimental title residue analysis

Run a standalone, read-only diagnostic before enabling edition-aware renaming:

```bash
python3 plex_library_maintainer.py --analyze-residue --log-file residues.log
```

The report compares each indexed top-level movie folder or loose file with its Plex title and year. It removes recognized technical/release tokens from the residual text, reports possible edition labels, unexplained material, and titles that could not be matched uniquely, and counts recurring residues. Use `--verbose` for console detail. The default output is a summary. This mode does not change M1/M2/M3 behavior or apply proposed edition tags. It rejects write and other operation modes. Edition candidates are heuristic and require review; translated titles and spelling differences may be unmatched.

## Side-by-side rename preview

Use normal dry-run maintenance with `--rename-preview FILE` to export actionable folder renames and root-file moves in a UTF-8 TSV file (with BOM for spreadsheet compatibility):

```bash
python3 plex_library_maintainer.py --rename-preview rename-preview.tsv
```

Open the TSV in a spreadsheet or text editor. Current and proposed names appear in adjacent columns, followed by complete paths. For loose files the proposed name includes the destination folder. Blocked and suspicious operations are excluded; use the detailed log to review these separately. The requested filename is a base name: every nonempty preview receives a timestamp before its extension (for example, `rename-preview-20260101-120000-123456.tsv`). Files are created exclusively, with a numeric suffix if necessary, so repeated executions preserve all previous reports. If no proposals are selected, no TSV is created and the run finishes normally. The actual output filename is printed in the summary. This option cannot be combined with write or other operation modes. It is an informational export, not an executable approval plan. Keep it private because it contains local paths. Edition inference is not yet integrated into maintenance; do not apply plans that could discard edition information.

## Category-based maintenance

Normal M1/M2 runs show a category breakdown of actionable proposals. Use repeatable `--category` flags or comma-separated names to filter both the dry-run and TSV export. `cosmetic` selects punctuation, capitalization, whitespace and cosmetic_mixed. Technical tags and missing years are also enabled for writes after review. Other categories are diagnostic and provisional until edition-aware maintenance is integrated. Normal M1/M2 writes require an explicit category selection and currently accept only cosmetic categories, technical_tags, missing_year and root_file_move. Run root_file_move writes separately from M1 folder renames so the destination inventory is not changed by another operation in the same run. M3 execution is unchanged. The write command recomputes proposals; it is not yet a saved-plan executor. Example:

```bash
python3 plex_library_maintainer.py --category cosmetic --rename-preview cosmetic.tsv
python3 plex_library_maintainer.py --category cosmetic --write
```

After reviewing the technical tag preview, apply only that category with:

```bash
python3 plex_library_maintainer.py --category technical_tags --write
```
The selection is recomputed at execution time; review a fresh preview if the library changes. All existing collision and suspicious-match checks remain active.

After reviewing the missing-year preview, apply only that category with:

```bash
python3 plex_library_maintainer.py --category missing_year --write
```

## Root movie companions (M2)

Root movie previews include an `Associated files` count, not a long filename list. M2 uses the existing M3 filename association rule (matching video stem or stem followed by a dot) for known subtitle and auxiliary extensions. It checks all root videos, including unindexed videos, to reject ambiguous matches. Unknown matching entries, generic root subtitle directories, unsafe files and inferred editions requiring review are blocked. Existing safe canonical directories and shared destination folders are allowed. A filename collision allocates a common numbered stem (1), (2), etc. for the video and its companions, retaining subtitle qualifiers. Execution rechecks the group and exact destinations, creates the directory only if needed, moves companions first and video last, and records each file move in the per-run audit log. On failure it attempts rollback and records rollback errors. M2 write is enabled after review of the revised previews. No automatic association is attempted for unrelated names.

Root move summaries explicitly report candidate, blocked and ready counts and reasons for blocked candidates. Apply reviewed M2 proposals with `python3 plex_library_maintainer.py --category root_file_move --write`. Do not combine this write with other categories.

Review summaries break down blocked cases by reason without changing write eligibility.

Physical collection folders (not Plex collections) are preserved by M1/M3. Set `tools.library_maintainer.collection_prefix` in config to change the default `_`; an empty string disables recognition. Other tools are unaffected.

Well-formed non-trailing edition markers are preserved in proposed canonical names. Pure repositioning is classified as `edition_format`; it remains preview-only pending review. Malformed or repeated markers are blocked.

Local `plextools.json` schema version 1 declares `primary_title` (title/year) and `associated_titles` (array of title/year objects, optionally relationship/type). Exact indexed membership is required; mismatches and invalid metadata protect the folder and generate a review. Titles and years are the initial identity keys; external IDs are not yet queried. No Plex metadata is modified.

Use `--review-preview reviews.tsv` to export association candidates. A unique canonical folder-name match suggests the primary title. Ambiguous primary titles are left blank for manual resolution. Empty exports are skipped; TSV names are timestamped and exclusive.

Mark `ASSOCIATE` on every associated member of a folder and fill the primary title/year when no unique suggestion exists. Leave unresolved folders blank. `--apply-review FILE` validates the complete approval against current indexed membership; add `--write` to create the JSON with an audit log. Existing declarations are never overwritten in this initial implementation; mismatches require manual correction. No media moves are performed.

Implicit edition candidates are now preserved in proposed folder names using `{edition-...}`. `edition_detected` remains preview-only, and inferred editions cannot be merged through M3. Residue matching handles Unicode accents, superscript digits and additional technical tokens. Unknown or ambiguous residues remain diagnostic; no automatic edition approval is performed.
