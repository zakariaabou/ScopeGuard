import unittest

from typer.testing import CliRunner

from scopeguard.cli import app


class CliTests(unittest.TestCase):
    def test_version(self) -> None:
        result = CliRunner().invoke(app, ["--version"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout.strip(), "ScopeGuard 0.4.0")
