import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ChangedFile:
    path: str
    status: str
    old_path: str | None = None


def git(repo: Path, *args: str) -> bytes:
    try:
        return subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, check=True
        ).stdout
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode(errors="replace").strip()
        raise ValueError(detail or "No common Git ancestor") from exc


def merge_base(repo: Path, base: str) -> str:
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", base + "^{commit}")
    return git(repo, "merge-base", commit.decode().strip(), "HEAD").decode().strip()


def changed_files(repo: Path, base: str) -> list[ChangedFile]:
    start = merge_base(repo, base)
    raw = git(repo, "diff", "-M", "--name-status", "-z", start, "HEAD", "--")
    fields = iter(os.fsdecode(raw).split("\0")[:-1])
    changes = []
    for token in fields:
        path = next(fields)
        if token.startswith("R"):
            changes.append(ChangedFile(next(fields), "R", path))
        else:
            changes.append(ChangedFile(path, token[0]))
    return changes
