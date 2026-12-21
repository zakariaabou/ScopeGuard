import sqlite3
from unittest.mock import patch

import pytest

from scopeguard import selection
from scopeguard.analysis.cache import risks
from scopeguard.git.diff import ChangedFile
from scopeguard.runner.discovery import Case


@pytest.mark.parametrize(("path", "source", "expected"), [
    ("requirements.txt", "", "dependency"),
    ("tests/conftest.py", "", "fixture"),
    ("lib.py", "@pytest.fixture()\ndef f(): pass", "fixture"),
    ("lib.py", "from importlib import import_module as load", "dynamic import"),
    ("lib.py", "X = 1", "module-level"),
    ("lib.py", "def bad(", "analysis failed"),
    ("bad.db", "", "unreadable"),
])
def test_expand_to_every_case(tmp_path, path, source, expected):
    def inspect(*args):
        return {"risks": {path: risks(source, path)}}

    mocks = {
        "clean_head": lambda _: "head", "merge_base": lambda *_: "base",
        "discover": lambda _: [Case(n, n, []) for n in ("a", "b")],
        "changed_files": lambda *_: [ChangedFile(path, "M")],
        "changes": lambda *_: {"old": ["lib"], "new": []}, "analyze": inspect,
    }
    with patch.multiple(selection, **mocks), patch.object(selection, "load") as load:
        load.return_value = {"a": {"test.a"}, "b": {"test.b"}}
        if path == "bad.db":
            load.side_effect = sqlite3.DatabaseError()
        report = selection.explain(tmp_path, "main")
        result = report.selected()
        assert all(row.selected for row in report.decisions)
        assert set(result) == {"a", "b"}
        assert all(expected in reasons[0] for reasons in result.values())
