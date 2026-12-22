# Controlled regression experiment

Run `uv run python benchmarks/compare.py` from the repository root after
`uv sync --python 3.12`. The script writes results.json. CI uses Ubuntu and
records the Python and pytest versions. Only the disposable project is edited.

Twelve cases each wait 55 ms to simulate I/O. Two use the tax function via
a direct call chain or getattr. Ten are unrelated. After a successful baseline,
the experiment replaces 1 with 1 + 0 and then 999, comparing each to main.

Each strategy runs three times in a fixed order on the same machine. The
first run may populate caches. Times are medians, including process startup
and selection but excluding the one-time baseline. Selection overhead includes
collection for targeted strategies. Static and coverage use only their own
evidence. Hybrid runs the production plan with its fallback rules.

Reduction is one minus the selected fraction. Speedup is full time divided
by total strategy time. Recall counts failing node IDs reproduced relative
to the full suite. It is null when no test fails. Missed IDs are listed.
These synthetic timings do not predict savings for another repository.
