"""Collect import and call dependencies without executing project code."""

import ast
from dataclasses import dataclass, field
from importlib.util import resolve_name

from .symbols import module_name


@dataclass(frozen=True)
class Dependency:
    caller: str
    kind: str
    expression: str
    line: int
    target: str | None  # None means the selection engine must handle uncertainty.


@dataclass
class Scope:
    name: str
    parent: "Scope | None" = None
    is_class: bool = False
    bindings: dict[str, set[str | None]] = field(default_factory=dict)

    def bind(self, name: str, target: str | None) -> None:
        self.bindings.setdefault(name, set()).add(target)

    def lookup(self, name: str) -> str | None:
        if "*" in self.bindings:
            return None
        if name in self.bindings:
            choices = self.bindings[name]
            return next(iter(choices)) if len(choices) == 1 else None
        return self.parent.lookup(name) if self.parent else None


def call_target(scope: Scope, expr: ast.expr) -> str | None:
    if isinstance(expr, ast.Name):
        return scope.lookup(expr.id)
    if isinstance(expr, ast.Attribute):
        base = call_target(scope, expr.value)
        if base:
            return f"{base}.{expr.attr}"
    return None


class Resolver(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        module = module_name(path)
        self.scope = Scope(module)
        self.package = module if path.endswith("/__init__.py") else module.rpartition(".")[0]
        self.imports: list[Dependency] = []
        self.calls: list[tuple[Scope, ast.Call]] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            root = alias.name.split(".")[0]
            self.scope.bind(alias.asname or root, alias.name if alias.asname else root)
            self.imports.append(Dependency(
                self.scope.name, "import", alias.name, node.lineno, alias.name
            ))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        prefix = "." * node.level + (node.module or "")
        try:
            module = resolve_name(prefix, self.package)
        except ImportError:
            module = ""
        for alias in node.names:
            target = f"{module}.{alias.name}" if module and alias.name != "*" else None
            self.scope.bind(alias.asname or alias.name, target)
            self.imports.append(Dependency(
                self.scope.name, "import", ast.unparse(node), node.lineno, target
            ))

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.scope.bind(node.id, None)

    def visit_Call(self, node: ast.Call) -> None:
        self.calls.append((self.scope, node))
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for expr in [*node.bases, *node.keywords]:
            self.visit(expr)
        self.definition(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.definition(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.definition(node)

    def definition(self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) -> None:
        outer = self.scope
        name = f"{outer.name}.{node.name}"
        outer.bind(node.name, name)
        for decorator in node.decorator_list:
            self.visit(decorator)
        parent = outer.parent if outer.is_class else outer
        inner = Scope(name, parent, isinstance(node, ast.ClassDef))
        if not isinstance(node, ast.ClassDef):
            self.visit(node.args)
            for arg in ast.walk(node.args):
                if isinstance(arg, ast.arg):
                    inner.bind(arg.arg, None)
        self.scope = inner
        for statement in node.body:
            self.visit(statement)
        self.scope = outer


def dependencies(source: str | bytes, path: str) -> list[Dependency]:
    resolver = Resolver(path)
    resolver.visit(ast.parse(source, filename=path))
    # Resolve after collecting bindings so later definitions are visible.
    result = resolver.imports.copy()
    for scope, call in resolver.calls:
        target = call_target(scope, call.func)
        if target in {"importlib.import_module", "builtins.__import__"}:
            target = None
        result.append(Dependency(
            scope.name, "call", ast.unparse(call.func), call.lineno, target
        ))
    return sorted(result, key=lambda edge: edge.line)
