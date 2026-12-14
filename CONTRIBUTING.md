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
