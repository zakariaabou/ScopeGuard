from pathlib import Path
from typing import TypedDict

from ..analysis.changes import changes
from ..git.diff import merge_base
from ..runner.discovery import Case, discover
from .builder import build, snapshot
from .cycles import cycles
from .impact import propagate


class Analysis(TypedDict):
    collected: int
    impacted: int
    paths: dict[str, list[str]]
    cycles: dict[str, list[list[str]]]
    unresolved: dict[str, int]
    risks: dict[str, list[str]]


def analyze(repo: Path, base: str, cases: list[Case] | None = None) -> Analysis:
    """Preview static candidates from either revision, without executing tests."""
    edits = changes(repo, base)
    if cases is None:
        cases = discover(repo)
    selected: dict[str, list[str]] = {}
    groups: dict[str, list[list[str]]] = {}
    unresolved: dict[str, int] = {}
    risks: dict[str, list[str]] = {}
    for side, ref in [("new", "HEAD"), ("old", merge_base(repo, base))]:
        graph = build(snapshot(repo, ref), repo / ".scopeguard/ast")
        for path, flags in graph.graph["risks"].items():
            if flags:
                risks[path] = sorted(set(risks.get(path, [])).union(flags))
        groups[side] = cycles(graph)
        unresolved[side] = len(graph.graph["unresolved"])
        impact = propagate(graph, edits[side])
        # Include all same-name fixture candidates when scopes overlap.
        by_name: dict[str, list[str]] = {}
        for symbol in impact.next_step:
            by_name.setdefault(symbol.rsplit(".", 1)[-1], []).append(symbol)
        for case in cases:
            if case.nodeid in selected:
                continue
            candidates = [case.symbol]
            for fixture in case.fixtures:
                candidates.extend(by_name.get(fixture, []))
            for candidate in candidates:
                if candidate in impact.next_step:
                    selected[case.nodeid] = impact.path(candidate)
                    break
    return {
        "collected": len(cases),
        "impacted": len(selected),
        "paths": selected,
        "cycles": groups,
        "unresolved": unresolved,
        "risks": risks,
    }
