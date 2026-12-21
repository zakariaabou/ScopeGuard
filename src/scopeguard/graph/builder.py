import os
from collections.abc import Mapping
from pathlib import Path
from time import perf_counter

import networkx as nx

from ..analysis.cache import facts
from ..analysis.symbols import module_name
from ..git.diff import git


def repository() -> Path:
    return Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")))


def snapshot(repo: Path, revision: str) -> dict[str, bytes]:
    raw = git(repo, "ls-tree", "-rz", "--name-only", revision)
    paths = os.fsdecode(raw).split("\0")
    return {p: git(repo, "show", f"{revision}:{p}") for p in paths if p.endswith(".py")}


def build(sources: Mapping[str, str | bytes], cache: Path | None = None) -> nx.DiGraph:
    start = perf_counter()
    hits = 0
    graph = nx.DiGraph(unresolved=[], risks={})
    for path, source in sorted(sources.items()):
        info, hit = facts(source, path, cache)
        hits += int(hit)
        graph.graph["risks"][path] = info.flags
        module = module_name(path)
        graph.add_node(module, kind="module", path=path)
        for symbol in info.symbols:
            graph.add_node(symbol.qualified_name, kind=symbol.kind, path=path)
        for edge in info.edges:
            if edge.target is None:
                graph.graph["unresolved"].append(edge)
                continue
            graph.add_edge(edge.caller, edge.target)
            attrs = graph[edge.caller][edge.target]
            attrs.setdefault("relations", set()).add(edge.kind)
    graph.graph["metrics"] = {"hits": hits, "misses": len(sources) - hits,
                              "seconds": perf_counter() - start}
    return graph


def summary(graph: nx.DiGraph) -> dict[str, int]:
    return {
        "modules": sum(kind == "module" for _, kind in graph.nodes(data="kind")),
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "unresolved": len(graph.graph["unresolved"]),
    }
