import sqlite3
from contextlib import closing

from scopeguard.history import fingerprints, load, save


def test_reopen_and_reject_incomplete_or_incompatible_runs(tmp_path):
    path = tmp_path / "history.db"
    hits = {"test_a": {"m.f"}, "test_b": set()}
    hashes = fingerprints({"m.py": b"def f(): pass"})
    assert len(hashes["m.f"]) == 64
    save(path, "abc", hits, hashes)
    assert load(path, "abc") == hits
    assert load(path, "other") is None
    with closing(sqlite3.connect(path)) as db:
        db.execute("UPDATE runs SET complete=0")
        db.commit()
        assert load(path, "abc") is None
        db.execute("UPDATE runs SET complete=1, format='obsolete'")
        db.commit()
        assert load(path, "abc") is None
