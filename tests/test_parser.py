import unittest

from scopeguard.git.parser import DiffHunk, parse_hunks


class ParserTests(unittest.TestCase):
    def test_multiple_hunks(self) -> None:
        patch = b"@@ -2 +2 @@ def f():\n-old\n+new\n@@ -8,2 +7,0 @@\n-x\n-y\n"
        self.assertEqual(parse_hunks(patch), [
            DiffHunk(2, 1, 2, 1), DiffHunk(8, 2, 7, 0)
        ])

    def test_insertion_and_header_like_content(self) -> None:
        patch = b"@@ -0,0 +1,2 @@\n+@@ -3 +4 @@\n+line\n"
        self.assertEqual(parse_hunks(patch), [DiffHunk(0, 0, 1, 2)])
        self.assertEqual(parse_hunks(b""), [])
