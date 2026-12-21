from pathlib import Path

import pytest
from coverage import Coverage

from ..analysis.symbols import index_symbols, module_name


class Contexts:
    """Switch before setup and reset only after teardown."""

    def __init__(self, cov: Coverage) -> None:
        self.cov = cov
        self.hits: dict[str, set[str]] = {}
        self.expected: set[str] = set()

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        self.expected = {item.nodeid for item in session.items}

    def pytest_runtest_logstart(self, nodeid: str) -> None:
        self.cov.switch_context(nodeid)

    def pytest_runtest_logfinish(self, nodeid: str) -> None:
        self.cov.switch_context("")
        self.hits[nodeid] = set()


def measure(repo: Path) -> tuple[int, dict[str, set[str]]]:
    cov = Coverage(data_file=None, config_file=False, include=[str(repo / "*")],
                   omit=["*/.venv/*", "*/.scopeguard/*"], timid=True)
    plugin = Contexts(cov)
    cov.start()
    try:
        status = pytest.main(["-q"], plugins=[plugin])
    finally:
        cov.stop()
    if status or not plugin.hits or plugin.expected != plugin.hits.keys():
        return int(status) or 1, {}

    data = cov.get_data()
    for filename in data.measured_files():
        path = Path(filename)
        if path.suffix != ".py" or not path.is_relative_to(repo):
            continue
        name = path.relative_to(repo).as_posix()
        symbols = index_symbols(path.read_bytes(), name)
        for line, contexts in data.contexts_by_lineno(filename).items():
            owner = next((s.qualified_name for s in reversed(symbols)
                          if s.start <= line <= s.end), module_name(name))
            for context in contexts:
                if context in plugin.hits:
                    plugin.hits[context].update((owner, module_name(name)))
    return 0, plugin.hits
