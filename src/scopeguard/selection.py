from pathlib import Path

from .analysis.changes import changes
from .git.diff import changed_files, merge_base
from .graph.analyze import analyze
from .history import clean_head, load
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
    head = clean_head(repo)
    start = merge_base(repo, base)
    cases = discover(repo)
    if clean_head(repo) != head:
        raise ValueError("HEAD changed during collection")
    nodes = [case.nodeid for case in cases]
    history = load(repo / ".scopeguard/history.db", start)
    if history is None:
        return {node: ["no compatible baseline"] for node in nodes}
    files = {f.path for f in changed_files(repo, start)}
    if any(not p.endswith(".py") or Path(p).name == "conftest.py" for p in files):
        return {node: ["configuration or non-Python change"] for node in nodes}
    edits = changes(repo, start)
    paths = analyze(repo, start, cases)["paths"]
    if not isinstance(paths, dict):
        raise ValueError("Missing static analysis results")
    return select(nodes, set(paths), history, set(edits["old"] + edits["new"]), files)
