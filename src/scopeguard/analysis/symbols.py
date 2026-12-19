import ast
from dataclasses import dataclass
from pathlib import PurePosixPath


def module_name(path: str) -> str:
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts[0] == "src" and len(parts) > 1:
        parts.pop(0)
    if parts[-1] == "__init__" and len(parts) > 1:
        parts.pop()
    return ".".join(parts)


@dataclass(frozen=True)
class Symbol:
    qualified_name: str
    kind: str
    path: str
    start: int
    end: int


class SymbolVisitor(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        self.path = path
        self.stack: list[Symbol] = []
        self.symbols: list[Symbol] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.definition(node, "class")

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.definition(node, "function")

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.definition(node, "async function")

    def definition(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, kind: str
    ) -> None:
        parent = self.stack[-1] if self.stack else None
        prefix = parent.qualified_name if parent else module_name(self.path)
        if parent and parent.kind == "class":
            kind = kind.replace("function", "method")
        start = node.decorator_list[0].lineno if node.decorator_list else node.lineno
        symbol = Symbol(f"{prefix}.{node.name}", kind, self.path,
                        start, node.end_lineno or node.lineno)
        self.symbols.append(symbol)
        self.stack.append(symbol)
        self.generic_visit(node)
        self.stack.pop()


def index_symbols(source: str | bytes, path: str) -> list[Symbol]:
    visitor = SymbolVisitor(path)
    visitor.visit(ast.parse(source, filename=path))
    return visitor.symbols
