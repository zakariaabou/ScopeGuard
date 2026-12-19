import unittest

from scopeguard.analysis.symbols import index_symbols


class SymbolTests(unittest.TestCase):
    def test_scopes_and_decorators(self) -> None:
        source = """class A:
    @wrap
    async def run(self):
        def inner(): pass
    def sync(self): pass
def free(): pass
"""
        symbols = index_symbols(source, "src/pkg/mod.py")
        self.assertEqual([(s.qualified_name, s.kind, s.start, s.end) for s in symbols], [
            ("pkg.mod.A", "class", 1, 5),
            ("pkg.mod.A.run", "async method", 2, 4),
            ("pkg.mod.A.run.inner", "function", 4, 4),
            ("pkg.mod.A.sync", "method", 5, 5),
            ("pkg.mod.free", "function", 6, 6),
        ])

    def test_syntax_error(self) -> None:
        with self.assertRaises(SyntaxError) as error:
            index_symbols("\ndef bad(", "bad.py")
        self.assertEqual((error.exception.filename, error.exception.lineno), ("bad.py", 2))
