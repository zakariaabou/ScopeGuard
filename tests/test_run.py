import json
import subprocess
import sys


def test_baseline_preview_empty_and_failure(tmp_path):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=Demo", "-c", "user.email=a@example.org",
                        "-c", "commit.gpgsign=false", *args], cwd=tmp_path, check=True)

    def cli(*args, expected=0):
        result = subprocess.run(
            [sys.executable, "-c", "from scopeguard.cli import app; app()", *args],
            cwd=tmp_path, text=True, capture_output=True, check=False,
        )
        assert result.returncode == expected, result.stdout + result.stderr
        return result.stdout

    git("init", "-b", "main")
    (tmp_path / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n.scopeguard/\nran\n")
    source = tmp_path / "calc.py"
    source.write_text("def tax(): return 1\n")
    (tmp_path / "test_calc.py").write_text("""
from pathlib import Path
import calc
def test_tax():
    Path("ran").touch()
    assert getattr(calc, "tax")() == 1
def test_other(): pass
""")
    git("add", ".")
    git("commit", "-m", "base")
    marker = tmp_path / "ran"
    assert json.loads(cli("run", "--dry-run"))["count"] == 2
    assert not marker.exists()
    cli("baseline")
    marker.unlink()
    assert "No tests selected" in cli("run")
    assert not marker.exists()
    git("switch", "-c", "change")
    source.write_text("def tax(): return 999\n")
    git("commit", "-am", "change tax")
    preview = json.loads(cli("run", "--base", "main", "--dry-run"))
    assert preview["selected"] == {"test_calc.py::test_tax": ["historical coverage"]}
    report = json.loads(cli("explain", "--format", "json"))
    assert report["totals"] == {"collected": 2, "selected": 1, "skipped": 1}
    assert report["decisions"][0]["covered"] == ["calc.tax"]
    assert all(row["reasons"] for row in report["decisions"])
    assert not marker.exists()
    output = cli("run", expected=1)
    assert marker.exists()
    report = json.loads(output.splitlines()[-1])
    assert report["exit_code"] == 1
    assert report["pytest_seconds"] > 0
