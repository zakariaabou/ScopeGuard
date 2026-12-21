import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import coverage
import pytest

from .analysis.symbols import index_symbols, module_name
from .git.diff import git

FORMAT = f"1/{sys.version_info[:2]}/{pytest.__version__}/{coverage.__version__}"
SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
 id INTEGER PRIMARY KEY, sha TEXT, format TEXT, complete INTEGER DEFAULT 0,
 created TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS revisions ON runs(sha, format, complete);
CREATE TABLE IF NOT EXISTS tests(run INTEGER, node TEXT, PRIMARY KEY(run,node));
CREATE TABLE IF NOT EXISTS symbols(run INTEGER, name TEXT, digest TEXT,
 PRIMARY KEY(run,name));
CREATE TABLE IF NOT EXISTS hits(run INTEGER, node TEXT, symbol TEXT,
 PRIMARY KEY(run,node,symbol));
CREATE INDEX IF NOT EXISTS by_symbol ON hits(run,symbol);
"""


def clean_head(repo: Path) -> str:
    if git(repo, "status", "--porcelain", "--untracked-files=all", "--",
           ".", ":(exclude).scopeguard"):
        raise ValueError("Commit or stash working tree changes before measuring or selecting")
    return git(repo, "rev-parse", "HEAD").decode().strip()


def fingerprints(sources: dict[str, bytes]) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for path, content in sources.items():
        hashes[module_name(path)] = hashlib.sha256(content).hexdigest()
        lines = content.splitlines(keepends=True)
        for symbol in index_symbols(content, path):
            body = b"".join(lines[symbol.start - 1:symbol.end])
            hashes[symbol.qualified_name] = hashlib.sha256(body).hexdigest()
    return hashes


def save(path: Path, sha: str, hits: dict[str, set[str]], hashes: dict[str, str]) -> None:
    if not hits:
        raise ValueError("Empty baseline")
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(SCHEMA)
        run = db.execute("INSERT INTO runs(sha,format) VALUES (?,?)", (sha, FORMAT)).lastrowid
        db.executemany("INSERT INTO tests VALUES (?,?)", [(run, n) for n in hits])
        db.executemany("INSERT INTO symbols VALUES (?,?,?)",
                       [(run, name, digest) for name, digest in hashes.items()])
        db.executemany("INSERT INTO hits VALUES (?,?,?)",
                       ((run, n, s) for n, names in hits.items() for s in names))
        db.execute("UPDATE runs SET complete=1 WHERE id=?", (run,))


def load(path: Path, sha: str) -> dict[str, set[str]] | None:
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path)) as db:
        row = db.execute(
            "SELECT id FROM runs WHERE sha=? AND format=? AND complete=1 ORDER BY id DESC LIMIT 1",
            (sha, FORMAT),
        ).fetchone()
        if not row:
            return None
        result: dict[str, set[str]] = {}
        for node, symbol in db.execute(
            "SELECT node,symbol FROM tests LEFT JOIN hits USING(run,node) WHERE run=?", row
        ):
            names = result.setdefault(node, set())
            if symbol is not None:
                names.add(symbol)
        return result or None
