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
