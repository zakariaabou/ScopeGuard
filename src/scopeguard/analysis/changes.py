from pathlib import Path

from ..git.diff import changed_files, git, merge_base
from ..git.parser import changed_ranges
from .cache import facts
from .symbols import module_name


def affected(source: bytes, path: str, spans: list[range] | None,
             cache: Path | None = None) -> set[str]:
    """None means the entire module was added, removed or moved."""
    symbols = facts(source, path, cache)[0].symbols
    module = module_name(path)
    if spans is None:
        return {module, *(s.qualified_name for s in symbols)}

    names: set[str] = set()
    for lines in spans:
        for line in lines:
            # AST visits children after their enclosing definitions.
            owner = next(
                (s for s in reversed(symbols) if s.start <= line <= s.end), None
            )
            names.add(owner.qualified_name if owner else module)
    return names


def changes(repo: Path, base: str) -> dict[str, list[str]]:
    start = merge_base(repo, base)
    cache = repo / ".scopeguard/ast"
    old: set[str] = set()
    new: set[str] = set()
    for file in changed_files(repo, start):
        before = file.old_path or file.path
        after = file.path
        old_lines = new_lines = None
        if file.status == "M" and after.endswith(".py"):
            hunks = changed_ranges(repo, start, after)
            if hunks:
                old_lines = [range(h.old_start, h.old_start + h.old_count) for h in hunks]
                new_lines = [range(h.new_start, h.new_start + h.new_count) for h in hunks]
        if file.status != "A" and before.endswith(".py"):
            old.update(affected(git(repo, "show", f"{start}:{before}"), before, old_lines, cache))
        if file.status != "D" and after.endswith(".py"):
            new.update(affected(git(repo, "show", f"HEAD:{after}"), after, new_lines, cache))
    return {"old": sorted(old), "new": sorted(new)}
