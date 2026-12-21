# Local development

Install Git and uv, then run `uv sync --python 3.12` from the repository root.
Check the installation with `uv run scopeguard --version`.
Run `uv run pytest`, `uv run ruff check .` and `uv run mypy src` before committing.

From the repository root, compare committed changes with the common ancestor of main and HEAD.

- `uv run scopeguard diff --base main` lists file statuses.
- `uv run scopeguard lines src/example.py --base main` prints JSON ranges.
  Starts are one-based for nonempty ranges. A zero count indicates an empty side.
  For renames, query both paths separately to see deletion and addition ranges.

## Static analysis (v0.2)

Run `uv run scopeguard changes --base main` to compare committed Python symbols.
The JSON arrays `old` and `new` refer to the merge base and HEAD. A renamed
function appears under both names. Global edits use the module name.

Use the Python API for dependencies, without importing the analyzed package.

```python
from scopeguard.analysis.resolver import dependencies

source = "from .payment import tax as rate\ndef total(): return rate(10)"
for edge in dependencies(source, "shop/order.py"):
    print(edge.caller, edge.kind, edge.target)
```

Targets are lexical candidates. A missing target indicates uncertainty.
Runtime dispatch, re-exports, control flow and arbitrary assignments are
not fully modeled. Do not skip tests based on these edges alone.

## Dependency graph and pytest discovery (v0.3)

Run `uv run scopeguard graph` to count nodes and edges at HEAD and list
recursive groups. An edge points from a caller to its dependency.

Run `uv run scopeguard analyze --base main` in a trusted, clean checkout.
Git supplies both committed snapshots. Pytest collects the current working tree
in a subprocess, importing modules and plugins without running test bodies.
Failed or empty collection returns a nonzero exit status.

The JSON preview maps affected node IDs to example dependency paths.
Fixture matching uses names and can include unrelated fixtures. Dynamic calls,
module side effects and uncommitted changes can invalidate the preview.
Continue running the full suite until coverage and fallback rules are available.

## Hybrid selection (v0.4)

Use a trusted, clean checkout. Ignore `.scopeguard/` and Python caches in Git.
Run these commands from the repository root in the same checkout.

1. On main, run `uv run scopeguard baseline` to execute the entire suite.
   Only a successful run stores the revision and per-test coverage in
   `.scopeguard/history.db`. Keep this local database when switching branches.
2. Commit changes on a branch based on that revision.
3. Run `uv run scopeguard run --base main --dry-run` to inspect exact node IDs
   and reasons. Collection imports modules and plugins but skips test bodies.
4. Run `uv run scopeguard run --base main` to execute those tests and return
   the pytest status. An empty selection exits successfully without execution.

Missing or incompatible baselines, conftest changes and non-Python edits
select the whole suite. Dirty checkouts are rejected. A selected run never
replaces the full baseline. Coverage tracks the current process only.
Import-time code, shared fixtures, runtime dispatch and external inputs can
hide dependencies. Keep a full CI run as a check on this experimental command.

## Reliability and reports (v0.5)

Run `uv run scopeguard explain --base main` for one decision per test.
Add `--format json` or `--format html` to redirect a report to a file outside
the working tree. The report uses the same selection logic as `run`.
It shows static paths, historical matches and reasons for full selection.
Collection still imports your project. Collection errors stop the command.

ScopeGuard selects the full suite for invalid coverage, dependency or global
changes, detected dynamic imports with edits, fixture file changes and AST
parse failures. These rules cannot detect every form of dynamic dispatch.

Run `uv run scopeguard graph` twice on the same commit to compare cache
hits, misses and graph build seconds (excluding Git reads). Entries under
`.scopeguard/ast` depend on path, content, Python and schema version.
Each graph is assembled from the current snapshot. Obsolete entries stay
on disk but are not loaded for deleted files. Removing only this directory
resets the cache without deleting the SQLite baseline.
