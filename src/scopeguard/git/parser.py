import re
from dataclasses import dataclass
from pathlib import Path

from .diff import git, merge_base

HEADER = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)


@dataclass(frozen=True)
class DiffHunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int


def parse_hunks(patch: bytes) -> list[DiffHunk]:
    """Parse zero-context patches. An omitted count means one, not zero."""
    return [
        DiffHunk(int(a), int(b), int(c), int(d))
        for match in HEADER.finditer(patch)
        for a, b, c, d in [match.groups(b"1")]
    ]


def changed_ranges(repo: Path, base: str, path: str) -> list[DiffHunk]:
    start = merge_base(repo, base)
    patch = git(
        repo, "--literal-pathspecs", "diff", "--no-color", "--no-ext-diff",
        "--no-textconv", "--unified=0", start, "HEAD", "--", path,
    )
    return parse_hunks(patch)
