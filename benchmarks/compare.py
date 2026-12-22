"""Run a controlled comparison in a disposable Git repository."""

import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter

import pytest

from scopeguard.analysis.changes import changes
from scopeguard.git.diff import merge_base
from scopeguard.graph.analyze import analyze
from scopeguard.history import load
from scopeguard.runner.discovery import discover
from scopeguard.selection import plan

TESTS = """
import time
import pytest
import shop

@pytest.fixture(autouse=True)
def simulated_io():
    time.sleep(0.055)

def test_direct(): assert shop.total() == 10
def test_indirect(): assert getattr(shop, "tax")() == 1

@pytest.mark.parametrize("i", range(10))
def test_unrelated(i): assert i >= 0
"""
PLUGIN = """
from pathlib import Path

def pytest_runtest_logreport(report):
    if report.failed:
        with Path('failures.txt').open('a') as f:
            print(report.nodeid, file=f)
"""


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=Benchmark", "-c", "user.email=test@example.org",
                    "-c", "commit.gpgsign=false", *args], cwd=root, check=True, capture_output=True)


def choose(root, strategy):
    if strategy == "full":
        return None
    if strategy == "static":
        return sorted(analyze(root, "main")["paths"])
    if strategy == "coverage":
        history = load(root / ".scopeguard/history.db", merge_base(root, "main"))
        assert history
        changed = set(changes(root, "main")["old"])
        return [c.nodeid for c in discover(root) if history[c.nodeid] & changed]
    return list(plan(root, "main"))


def trial(root, strategy):
    log = root / "failures.txt"
    log.write_text("")
    start = perf_counter()
    nodes = choose(root, strategy)
    overhead = perf_counter() - start
    if nodes != []:
        result = subprocess.run([sys.executable, "-m", "pytest", "-q", *(nodes or [])],
                                cwd=root, capture_output=True, check=False)
        if result.returncode not in (0, 1) or bool(result.returncode) != bool(log.stat().st_size):
            raise RuntimeError(result.stdout + result.stderr)
    return overhead, perf_counter() - start, nodes, sorted(set(log.read_text().splitlines()))


def compare(root):
    count = len(discover(root))
    results = {}
    for method in ("full", "static", "coverage", "hybrid"):
        runs = [trial(root, method) for _ in range(3)]
        _, _, nodes, failed = runs[0]
        assert all(r[2:] == runs[0][2:] for r in runs)
        selected = count if nodes is None else len(nodes)
        total = median(r[1] for r in runs)
        if method == "full":
            reference = set(failed)
            duration = total
        missed = sorted(reference.difference(failed))
        results[method] = {
            "selected": selected, "reduction": round(1 - selected / count, 4),
            "overhead_ms": round(1000 * median(r[0] for r in runs), 1),
            "total_ms": round(1000 * total, 1), "speedup": round(duration / total, 3),
            "recall": 1 - len(missed) / len(reference) if reference else None,
            "missed": missed, "failures": failed,
        }
    return results


def main():
    report = {"python": platform.python_version(), "system": platform.system(),
              "pytest": pytest.__version__, "repetitions": 3}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        git(root, "init", "-b", "main")
        (root / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n.scopeguard/\nfailures.txt\n")
        (root / "test_shop.py").write_text(TESTS)
        (root / "conftest.py").write_text(PLUGIN)
        source = root / "shop.py"
        template = "def tax(): return {}\ndef total(): return 9 + tax()\n"
        source.write_text(template.format("1"))
        git(root, "add", ".")
        git(root, "commit", "-m", "base")
        subprocess.run(["scopeguard", "baseline"], cwd=root, check=True)
        git(root, "switch", "-c", "experiment")
        for label, expr in [("passing", "1 + 0"), ("regression", "999")]:
            source.write_text(template.format(expr))
            git(root, "commit", "-am", label)
            rows = compare(root)
            assert len(rows["full"]["failures"]) == (2 if label == "regression" else 0)
            report[label] = rows
            for method, row in rows.items():
                print("RESULT", label, method, json.dumps(row))
    print("ENVIRONMENT", platform.python_version(), platform.system(), pytest.__version__)
    Path("results.json").write_text(json.dumps(report, indent=2))
    if report["regression"]["hybrid"]["missed"]:
        raise SystemExit("Hybrid selection missed a regression")


if __name__ == "__main__":
    main()
