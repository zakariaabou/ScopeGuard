import subprocess
import sys

import pytest

from scopeguard.runner.discovery import discover


def test_collect_only_matches_pytest(tmp_path):
    (tmp_path / "test_demo.py").write_text("""
import pytest
from pathlib import Path

@pytest.fixture
def amount():
    Path("ran").touch()
    return 3

class TestShop:
    @pytest.mark.parametrize("rate", [1, 2])
    def test_total(self, rate, amount):
        Path("ran").touch()
""")
    cases = discover(tmp_path)
    reference = subprocess.check_output(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=tmp_path, text=True,
    )
    assert [case.nodeid for case in cases] == [
        line for line in reference.splitlines() if line.startswith("test_demo.py::")
    ]
    assert len(cases) == 2
    assert all("amount" in case.fixtures for case in cases)
    assert cases[0].symbol == "test_demo.TestShop.test_total"
    assert not (tmp_path / "ran").exists()


def test_broken_collection(tmp_path):
    (tmp_path / "test_bad.py").write_text("def broken(")
    with pytest.raises(ValueError, match="pytest collection failed"):
        discover(tmp_path)
