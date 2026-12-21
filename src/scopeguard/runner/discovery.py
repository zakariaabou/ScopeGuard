import json
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import pytest

from ..analysis.symbols import module_name


@dataclass(frozen=True)
class Case:
    nodeid: str
    symbol: str
    fixtures: list[str]


class Collector:
    def __init__(self) -> None:
        self.cases: list[Case] = []

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        for item in session.items:
            path = item.path.relative_to(Path.cwd()).as_posix()
            parts = [module_name(path)]
            for node in item.listchain():
                if isinstance(node, pytest.Class):
                    parts.append(node.name)
            if isinstance(item, pytest.Function):
                parts.append(item.originalname or item.name)
            else:
                parts.append(item.name)
            fixtures = sorted(set(getattr(item, "fixturenames", [])))
            self.cases.append(Case(item.nodeid, ".".join(parts), fixtures))


def discover(repo: Path) -> list[Case]:
    """Collect in a fresh interpreter. Never parse human-readable pytest output."""
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "items.json"
        process = subprocess.run(
            [sys.executable, "-m", "scopeguard.runner.discovery", str(output)],
            cwd=repo, capture_output=True, text=True, errors="replace", check=False,
        )
        if process.returncode or not output.exists():
            raise ValueError(f"pytest collection failed\n{process.stdout}\n{process.stderr}")
        return [Case(**row) for row in json.loads(output.read_text(encoding="utf-8"))]


if __name__ == "__main__":
    collector = Collector()
    status = pytest.main(["--collect-only", "-q"], plugins=[collector])
    if status != pytest.ExitCode.OK:
        sys.exit(status)
    Path(sys.argv[1]).write_text(
        json.dumps([asdict(case) for case in collector.cases]), encoding="utf-8"
    )
