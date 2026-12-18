# Local development

Install Git and uv, then run `uv sync --python 3.12` from the repository root.
Check the installation with `uv run scopeguard --version`.
Run `uv run pytest`, `uv run ruff check .` and `uv run mypy src` before committing.

From the repository root, compare committed changes with the common ancestor of main and HEAD.

- `uv run scopeguard diff --base main` lists file statuses.
- `uv run scopeguard lines src/example.py --base main` prints JSON ranges.
  Starts are one-based for nonempty ranges. A zero count indicates an empty side.
  For renames, query both paths separately to see deletion and addition ranges.
