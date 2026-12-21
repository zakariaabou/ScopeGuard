import json
import subprocess
import sys


def test_per_case_contexts(tmp_path):
    (tmp_path / "test_sample.py").write_text("""
import pytest
def shared(): return 42
def setup_helper(): pass
def cleanup(): pass
@pytest.fixture
def resource():
    setup_helper()
    yield
    cleanup()
def test_one(resource): shared()
def test_two(): shared()
""")
    code = """
import json
from pathlib import Path
from scopeguard.runner.measure import measure
status, hits = measure(Path.cwd())
assert status == 0
print(json.dumps({key: sorted(value) for key, value in hits.items()}))
"""
    output = subprocess.check_output([sys.executable, "-c", code], cwd=tmp_path, text=True)
    hits = json.loads(output.splitlines()[-1])
    first, second = (hits[f"test_sample.py::test_{n}"] for n in ("one", "two"))
    assert "test_sample.shared" in first and "test_sample.shared" in second
    assert {"test_sample.setup_helper", "test_sample.cleanup"} <= set(first)
    assert "test_sample.cleanup" not in second
