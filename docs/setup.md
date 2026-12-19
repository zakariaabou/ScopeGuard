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
