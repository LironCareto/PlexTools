# Contributing to PlexTools

## Automated tests

Run from the repository root:

```bash
python3 -m unittest discover -s tests -v
```

- Organize tests around observable behavior and safety guarantees, not individual commits.
- Extend an existing behavioral test with named `subTest` cases for variations of the same contract. Keep distinct tests for independent guarantees and regressions.
- Preserve meaningful assertions when consolidating tests. A lower test-method count is not a coverage target.
- Use ordinary module imports consistently; avoid reloading a module under multiple names. Keep mocks scoped and restore modified process state.
- Share fixtures only when they genuinely reduce duplication without obscuring the scenario. Use temporary directories and synthetic metadata; never access a real library or external account in unit tests.
- Prioritize dry-run isolation, explicit write authorization, collision and destination checks, edition and companion preservation, failure handling and audit integrity.
- Run the full suite before and after refactoring. Document consolidated scenarios and any remaining coverage gaps. Validate new production behavior separately with representative read-only runs before enabling writes.

## Privacy and review

Inspect changed paths and contents before every commit. Never commit personal infrastructure details, real media inventory, credentials, local configuration, reports, logs or account data. Use generic documentation and synthetic fixtures. Apply runtime artifact exclusions on every active branch. Review public issue and pull request text as well as code.

Use English commit messages and small, focused changes. Keep the roadmap and issue status aligned with validated progress.

## Publication gates

Enable the repository hooks in each local clone:

```bash
chmod +x .githooks/pre-commit .githooks/commit-msg .githooks/pre-push
git config --local core.hooksPath .githooks
python3 scripts/privacy_gate.py snapshot
python3 -m unittest discover -s tests -v
```

On POSIX systems the hooks must be executable. Some filesystems or checkout settings do not preserve executable bits. If the filesystem disallows execution, use an executable local hooks directory instead; do not assume configuration alone activates hooks.

The integration tests probe actual script execution in temporary directories, rather than assuming the system temporary directory permits execution. Set `PLEXTOOLS_TEST_TMPDIR` to a writable executable filesystem if automatic discovery fails. A successful test does not prove that the hooks in the production clone can execute; verify that separately.

The hooks inspect staged files, commit messages and outgoing commit snapshots.
A failed or incomplete scan blocks the corresponding local Git operation.
For private literal deny rules, edit the local file returned by
`git rev-parse --git-path privacy-deny.txt` (one literal per line, case-insensitive).
Never put those literals in tracked files, public messages or CI settings.

Direct remote API writes bypass local hooks. Before submitting any blob, tree,
commit, issue or pull request update, the publisher must inspect the exact
proposed paths and contents, including messages, using the privacy policy and
locally available private rules. Do not upload a candidate to GitHub merely to
test whether it is safe. If local inspection cannot be performed, stop the
publication. A remote check is not a substitute for this preflight.

The Privacy and tests workflow independently checks published snapshots,
available intermediate commits and unit tests. It is detective, not a
pre-publication privacy barrier. Hooks can be bypassed and pattern matching
cannot identify every private value, obfuscated secret or real media title.
Review all changes manually as well. Never print matched private values.

## Shared maintenance workflow

The shared core provides configuration, read-only catalogue access, probing,
reporting, immutable operation proposals, review decisions and execution
callbacks. Existing maintenance commands remain available.

For the operation-review workflow, run the Library Maintainer script with
`--export-operations example.review.json` and optionally a category filter.
For M3, use `--review-collision` with the same collision selector on export
and apply. Edit only the explicit approval booleans in the private manifest.
Run with `--apply-operations example.review.json` and the same selection to
check the current approved proposals without changing files. Add `--write`
only after reviewing the exact local plan. Execute one operation type per
run. Never publish manifests or audit logs.

The reviewed execution engine revalidates the selected plan before writes
and stops on failure. It is not a transactional filesystem engine: earlier
successful operations may remain after a failure, and concurrent filesystem
changes are not fully excluded. Keep other writers stopped while applying
plans. The legacy CLI is not retroactively converted to mandatory per-item
approval.

For real-catalogue compatibility, run from the repository root:

```bash
python3 scripts/validate_catalogue.py
```

This opens the configured Plex database read-only and prints aggregate counts
only. It compares episode part identity with the hierarchical inventory and
reports missing ancestors and shared indexed paths. It does not enumerate
unindexed files or establish physical identity of aliases and hardlinks.
A catalogue without indexed episodes cannot validate series compatibility.

## API publication preflight

The dependency-free JavaScript expression in `scripts/api_preflight.js`
returns a validator for exact UTF-8 blob entries and public messages. Use a
reviewed, pinned version of the validator in the publishing process, before
any remote write. Pass every proposed tree entry and message plus available
private literal rules to `prepare`. Send only the returned frozen entries
and messages, not the original mutable inputs. The validator rejects
unsupported blob references, symlinks, binary text and malformed paths
rather than attempting to inspect unseen content. For issue or pull request
text, pass no tree entries and include every public text field as a message.

Run its independent synthetic tests with Node.js:

```bash
node tests/test_api_preflight.js
```

This is a callable preventive guard, not an access-control boundary.
Unrestricted API credentials can bypass it. A publishing client must
explicitly invoke the guard, include private rules available in that client,
and stop on failure. The JavaScript and Python detectors have overlapping
coverage but are not formally equivalent. Never load unreviewed remote
JavaScript for publication.
