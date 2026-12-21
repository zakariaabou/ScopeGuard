import ast
import os
from collections.abc import Mapping
from pathlib import Path

import networkx as nx

from ..analysis.resolver import dependencies
from ..analysis.symbols import index_symbols, module_name
from ..git.diff import git


def repository() -> Path:
    return Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")))


def snapshot(repo: Path, revision: str) -> dict[str, bytes]:
    raw = git(repo, "ls-tree", "-rz", "--name-only", revision)
    paths = os.fsdecode(raw).split("\0")
    return {p: git(repo, "show", f"{revision}:{p}") for p in paths if p.endswith(".py")}


def risks(source: str | bytes, path: str) -> set[str]:
    flags: set[str] = set()
    for node in ast.walk(ast.parse(source, filename=path)):
        if isinstance(node, ast.alias) and node.name in {"import_module", "__import__"}:
            flags.add("dynamic import")
        if isinstance(node, (ast.Name, ast.Attribute)):
            name = node.id if isinstance(node, ast.Name) else node.attr
            if name in {"__import__", "import_module"}:
                flags.add("dynamic import")
        if isinstance(node, ast.alias) and node.name in {"fixture", "yield_fixture"}:
            flags.add("fixture")
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                func = decorator.func if isinstance(decorator, ast.Call) else decorator
                if ast.unparse(func).split(".")[-1] in {"fixture", "yield_fixture"}:
                    flags.add("fixture")
    return flags


def build(sources: Mapping[str, str | bytes]) -> nx.DiGraph:
    graph = nx.DiGraph(unresolved=[], risks={})
    for path, source in sorted(sources.items()):
        graph.graph["risks"][path] = risks(source, path)
        module = module_name(path)
        graph.add_node(module, kind="module", path=path)
        for symbol in index_symbols(source, path):
            graph.add_node(symbol.qualified_name, kind=symbol.kind, path=path)
        for edge in dependencies(source, path):
            if edge.target is None:
                graph.graph["unresolved"].append(edge)
                continue
            graph.add_edge(edge.caller, edge.target)
            attrs = graph[edge.caller][edge.target]
            attrs.setdefault("relations", set()).add(edge.kind)
    return graph


def summary(graph: nx.DiGraph) -> dict[str, int]:
    return {
        "modules": sum(kind == "module" for _, kind in graph.nodes(data="kind")),
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "unresolved": len(graph.graph["unresolved"]),
    }
