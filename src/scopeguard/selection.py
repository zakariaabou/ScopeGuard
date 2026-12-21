import sqlite3
from pathlib import Path

from .analysis.changes import changes
from .analysis.symbols import module_name
from .git.diff import changed_files, merge_base
from .graph.analyze import analyze
from .history import clean_head, load
from .report import Decision, Report
from .runner.discovery import discover


def select(
    nodes: list[str], static: set[str], history: dict[str, set[str]],
    changed: set[str], files: set[str],
) -> dict[str, list[str]]:
    reasons: dict[str, list[str]] = {}
    for node in nodes:
        evidence = []
        if node not in history:
            evidence.append("new test")
        if node.partition("::")[0] in files:
            evidence.append("modified test file")
        if node in static:
            evidence.append("static dependency")
        if history.get(node, set()) & changed:
            evidence.append("historical coverage")
        if evidence:
            reasons[node] = evidence
    return reasons


def plan(repo: Path, base: str) -> dict[str, list[str]]:
    return explain(repo, base).selected()


def explain(repo: Path, base: str) -> Report:
    head = clean_head(repo)
    start = merge_base(repo, base)
    cases = discover(repo)
    if clean_head(repo) != head:
        raise ValueError("HEAD changed during collection")
    nodes = [case.nodeid for case in cases]

    def full(reason: str) -> Report:
        return Report([Decision(node, True, [reason], [], []) for node in nodes])

    try:
        history = load(repo / ".scopeguard/history.db", start)
    except sqlite3.Error:
        return full("unreadable coverage database")
    if not history or not all(history.values()):
        return full("missing, incomplete or incompatible coverage")
    files = {p for f in changed_files(repo, start) for p in (f.path, f.old_path) if p}
    if any(Path(p).name == "conftest.py" for p in files):
        return full("shared pytest configuration or fixture change")
    if any(not p.endswith(".py") for p in files):
        return full("dependency, configuration or non-Python change")
    try:
        edits = changes(repo, start)
        report = analyze(repo, start, cases)
    except (SyntaxError, UnicodeError, RecursionError):
        return full("Python source analysis failed")
    for path, flags in report["risks"].items():
        if path in files and "fixture" in flags:
            return full(f"fixture file changed: {path}")
        if files and "dynamic import" in flags:
            return full(f"dynamic import in {path}")
    changed = set(edits["old"] + edits["new"])
    if changed.intersection(map(module_name, files)):
        return full("module-level change")
    paths = report["paths"]
    reasons = select(nodes, set(paths), history, changed, files)
    skipped = ["unchanged test with no known dependency or coverage match"]
    return Report([
        Decision(node, node in reasons, reasons.get(node, skipped), paths.get(node, []),
                 sorted(history.get(node, set()) & changed))
        for node in nodes
    ])
