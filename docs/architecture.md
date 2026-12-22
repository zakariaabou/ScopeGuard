# Architecture and operating model

## From edits to test IDs

The CLI reads the merge base and HEAD. Git zero-context hunks identify old
and new line ranges. The AST visitor maps them to the innermost definition
including its decorators. The old snapshot retains removed functions.

Each path and content hash identifies a JSON record of symbols, dependencies
and risk flags. A checksum mismatch causes a fresh parse. NetworkX rebuilds
a directed graph per revision with edges from caller to dependency. Reverse
breadth-first traversal retains a shortest witness path to a changed symbol.
Strongly connected components describe recursive groups.

Pytest collects exact node IDs in a subprocess. Analysis associates parameter
variants with their underlying function. Fixture matching uses names and may
include extra candidates. Coverage contexts span setup through teardown.
A complete run writes tests, symbol hashes and coverage links to SQLite in
one transaction. Lookup requires an exact base SHA and compatible runtime format.

The selector unions static paths, historical matches and mandatory cases,
including new tests and edited test files. It expands to all cases when it
detects a global edit, changed fixture file, dependency change, dynamic import,
parse failure or insufficient coverage. Test collection must itself succeed.
Both the CLI and CI consume the same per-case decisions.

## GitHub Actions

Pushes to main run the complete suite under coverage. Successful runs save
only the SQLite baseline under a key containing the main commit SHA.
Pull requests use read-only repository permissions and full history. They
restore the base SHA's cache without a prefix fallback. No PR step writes
the main baseline. A missing merge base or unusable baseline selects all tests.

The selection job writes counts to the step summary and uploads
`scopeguard-decisions` with the JSON report even if selected tests fail.
Their exit status fails the workflow. Successful selection is followed by a
full regression check. This intentionally trades speed for independent validation.
The package checks install the source archive and wheel separately outside
the checkout. The main branch also uploads benchmark results.

## Maintenance

Run `uv run ruff check .`, `uv run mypy src` and `uv run pytest -q`.
Rebuild the baseline after environment changes. Treat the local database,
cache and reports as private project data. Never restore an untrusted cache.
