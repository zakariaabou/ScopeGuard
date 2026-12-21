import subprocess
import sys
from pathlib import Path
from time import perf_counter


def execute(repo: Path, nodes: list[str]) -> tuple[int, float]:
    if not nodes:
        return 0, 0.0
    start = perf_counter()
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--", *nodes], cwd=repo, check=False
    )
    return result.returncode, perf_counter() - start
