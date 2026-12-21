"""Cache only file-local facts. Cross-file edges are rebuilt for each snapshot."""

import ast
import hashlib
import json
import sys
from contextlib import suppress
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from .resolver import Dependency, dependencies
from .symbols import Symbol, index_symbols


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


@dataclass
class Facts:
    symbols: list[Symbol]
    edges: list[Dependency]
    flags: list[str]


def facts(source: str | bytes, path: str, cache: Path | None) -> tuple[Facts, bool]:
    raw = source.encode() if isinstance(source, str) else source
    prefix = f"v1/{sys.implementation.cache_tag}/{path}\0".encode()
    key = hashlib.sha256(prefix + raw).hexdigest()
    if cache is not None:
        entry = cache / f"{key}.json"
        try:
            checksum, payload = entry.read_bytes().split(b"\n", 1)
            if checksum == hashlib.sha256(prefix + key.encode() + payload).hexdigest().encode():
                data = json.loads(payload)
                return Facts([Symbol(**s) for s in data["symbols"]],
                             [Dependency(**e) for e in data["edges"]], data["flags"]), True
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            pass

    result = Facts(index_symbols(source, path), dependencies(source, path),
                   sorted(risks(source, path)))
    if cache is not None:
        payload = json.dumps(asdict(result)).encode()
        digest = hashlib.sha256(prefix + key.encode() + payload).hexdigest().encode()
        with suppress(OSError):
            cache.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=cache, delete=False) as tmp:
                tmp.write(digest + b"\n" + payload)
            Path(tmp.name).replace(cache / f"{key}.json")
    return result, False
