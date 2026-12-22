import subprocess
import tempfile
import unittest
from pathlib import Path

from scopeguard.git.diff import ChangedFile, changed_files


class DiffTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-b", "main")
        for name in ("old name", "remove", "modify"):
            (self.repo / name).write_text(name + "\n")
        self.commit()
        self.git("switch", "-c", "feature")

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=t@example.org",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.repo, check=True, capture_output=True,
        )

    def commit(self) -> None:
        self.git("add", ".")
        self.git("commit", "-m", "fixture")

    def test_statuses(self) -> None:
        (self.repo / "old name").rename(self.repo / "new name")
        (self.repo / "remove").unlink()
        (self.repo / "modify").write_text("edited\n")
        (self.repo / "new file").write_text("added\n")
        self.commit()
        self.assertCountEqual(changed_files(self.repo, "main"), [
            ChangedFile("new name", "R", "old name"),
            ChangedFile("remove", "D"),
            ChangedFile("modify", "M"),
            ChangedFile("new file", "A"),
        ])

    def test_empty_and_invalid_base(self) -> None:
        self.assertEqual(changed_files(self.repo, "main"), [])
        with self.assertRaises(ValueError):
            changed_files(self.repo, "--help")

    def test_deleted_range(self) -> None:
        from scopeguard.git.parser import DiffHunk, changed_ranges

        (self.repo / "remove").unlink()
        self.commit()
        self.assertEqual(changed_ranges(self.repo, "main", "remove"), [
            DiffHunk(1, 1, 0, 0)
        ])

    def test_symbol_changes(self) -> None:
        from scopeguard.analysis.changes import changes

        path = self.repo / "calc.py"
        path.write_text("X = 1\ndef old(): pass\ndef gone(): pass\ndef keep(): pass\n")
        self.commit()
        path.write_text("X = 2\ndef new(): pass\ndef keep(): pass\n")
        self.commit()
        path.write_text("invalid working copy!")
        self.assertEqual(changes(self.repo, "HEAD~1"), {
            "old": ["calc", "calc.gone", "calc.old"],
            "new": ["calc", "calc.new"],
        })

    def test_module_move(self) -> None:
        from scopeguard.analysis.changes import changes

        path = self.repo / "a.py"
        path.write_text("def f(): pass\n")
        self.commit()
        path.rename(self.repo / "b.py")
        self.commit()
        self.assertEqual(changes(self.repo, "HEAD~1"), {
            "old": ["a", "a.f"], "new": ["b", "b.f"],
        })

    def test_analysis_preview(self) -> None:
        from scopeguard.graph.analyze import analyze

        source = self.repo / "shop.py"
        source.write_text("def tax(): return 1\ndef total(): return tax()\n")
        (self.repo / "test_shop.py").write_text(
            "from shop import total\ndef test_order(): total()\ndef test_user(): pass\n"
        )
        self.commit()
        source.write_text("def tax(): return 2\ndef total(): return tax()\n")
        self.commit()
        report = analyze(self.repo, "HEAD~1")
        self.assertEqual(report["collected"], 2)
        self.assertEqual(report["paths"], {
            "test_shop.py::test_order": ["test_shop.test_order", "shop.total", "shop.tax"]
        })

    def test_fixture_flags_survive_cached_analysis(self) -> None:
        from scopeguard.graph.analyze import analyze

        (self.repo / "tools.py").write_text("import pytest\n@pytest.fixture\ndef f(): pass\n")
        self.commit()
        for _ in range(2):
            report = analyze(self.repo, "HEAD", [])
            self.assertEqual(report["risks"], {"tools.py": ["fixture"]})
