# PlexTools roadmap

This document describes implementation order and architectural dependencies. GitHub issues and pull requests are the detailed work items; this roadmap is the strategic overview. Priorities are not delivery dates.

## Phase 0 — Stabilization and privacy

Status: baseline validated; ongoing safety requirements.

- [x] Review reachable Git history for private runtime artifacts and known sensitive patterns.
- [x] Strengthen exclusions for local reports, configuration and metadata.
- [x] Validate the seven maintenance increments with automated tests and a read-only library run.
- [ ] Validate association metadata creation on an approved real case before relying on it.
- [ ] Consolidate the automated test suite without reducing coverage ([#4](../../issues/4)).

The historical pattern audit is not proof of the absence of all secrets. Privacy checks remain mandatory for every future change. Prefer manual correction of exceptional cases over increasingly complex heuristics.

## Implementation sequence

| Order | Priority | Deliverable | Work item | Dependencies |
| --- | --- | --- | --- | --- |
| 1 | P1 | Test consolidation | [#4](../../issues/4) | Validated baseline |
| 2 | P1 | Shared core and review engine | Foundation | Baseline; test coverage |
| 3 | P1 | Minimal local review GUI | [#2](../../issues/2) | Shared core; review engine |
| 4 | P2 | Exact file duplicate detection | [#5](../../issues/5), first increment | Shared inventory; independent of language detection |
| 5 | P2 | Unknown track language detection | [#3](../../issues/3) | Shared inventory and probing |
| 6 | P2 | Equivalent-version comparison | [#5](../../issues/5), second increment | Existing M4; language evidence where needed |
| 7 | P2 | Advanced folder and extras organization | Maintenance follow-up | Review engine; GUI for convenient approval |
| 8 | P3 | Incremental MP4 normalizer integration | [PR #1](../../pull/1) | Review existing implementation; shared safety conventions |
| 9 | P3 | Plex-to-IMDb synchronization | [#6](../../issues/6) | Reliable title identity; supported IMDb mechanisms |

## Phase 1 — Shared foundation and GUI

Extract reusable components incrementally, avoiding a wholesale rewrite:

- Shared configuration, read-only Plex metadata access, file inventory and media probing.
- Structured operation plans and review decisions, with execution-time revalidation and audit records.
- A local GUI that presents current and proposed values side by side, supports filters and explicit approval, and executes only the approved, revalidated plan.
- Retain the CLI and local report workflows. Both interfaces should use the same underlying logic.

The first GUI release focuses on maintenance review rather than exposing every tool. Existing working behavior should remain available throughout the refactor.

## Phase 2 — Media intelligence

**Exact duplicates:** group by size, stream full-file checksums, distinguish hard links from separate copies, and report recoverable storage. Include files outside a single Plex metadata identity and unindexed media within the selected roots.

**Language detection:** identify unknown audio and subtitle languages using local analysis where practical. Separate detection from optional metadata repair; require review for low-confidence results.

**Equivalent versions:** extend existing M4 analysis using content/cut evidence, technical characteristics, audio and subtitle coverage, and visual quality. Language detection improves comparisons where track metadata is missing, but is not a prerequisite for every comparison. Preserve unique tracks and editions. Detection and recommendations only; no automatic deletion.

## Phase 3 — Advanced organization

Build on the review engine to support explicit separation of incorrectly grouped titles and optional native Plex extras organization. Preserve intentional physical collections and approved associations. Do not force physical folder structure to mirror Plex's logical model. Existing association metadata must be validated before any affected operation.

## Phase 4 — Independent integrations

- **MP4 normalizer:** review the open PR, consolidate common components where useful, and validate safe incremental operation before merging.
- **Plex-to-IMDb:** reuse suitable code after a privacy and compatibility review. Investigate supported IMDb writes and optional historical list imports, preserving viewing-event dates and provenance locally, including repeat viewings and titles absent from Plex. No reverse writes into Plex. Historical list-added dates are only user-approved proxies for viewing dates.

These integrations may be advanced independently if their prerequisites are satisfied; their position reflects priority, not a hard dependency on all previous phases.

## Dependency overview

```text
Validated baseline -> Test consolidation -> Shared core
                                             |
                                             +-> Review engine -> Minimal GUI
                                             |                  -> Advanced organization
                                             +-> Exact duplicates
                                             +-> Language detection -> Enhanced M4 comparisons
                                             +-> MP4 normalizer integration
                                             +-> Plex-to-IMDb integration
```

The GUI is an early review surface, not a mandatory dependency for read-only analysis. Exact duplicate detection can proceed independently of language detection. IMDb capability research and MP4 PR review can proceed independently of media intelligence work.

## Cross-cutting acceptance criteria

- Plex database access remains read-only.
- Default to dry-run; require explicit approval for writes, revalidate destinations, and preserve audit records.
- Never commit private infrastructure details, real library inventories, filenames or paths, logs, credentials, personal metadata or account history. Use synthetic fixtures; inspect both changed paths and content before committing. Local runtime outputs stay outside version control.
- Preserve existing CLI behavior and tests unless an intentional change is documented.
- Validate changes with automated tests and representative read-only runs before enabling write operations.
- Keep issue status and this roadmap aligned as priorities change. No automatic deletion is in scope for duplicate detection.
