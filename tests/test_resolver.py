import unittest

from scopeguard.analysis.resolver import dependencies


class ResolverTests(unittest.TestCase):
    def test_imports_and_forward_calls(self) -> None:
        source = """from .payment import calculate_tax as tax
import missing.tools as tools
def total():
    return tools.round(tax(price()))
def price(): return 10
"""
        edges = dependencies(source, "src/shop/order.py")
        self.assertEqual([e.target for e in edges], [
            "shop.payment.calculate_tax", "missing.tools", "missing.tools.round",
            "shop.payment.calculate_tax", "shop.order.price",
        ])
        self.assertEqual(edges[-1].caller, "shop.order.total")

    def test_uncertainty(self) -> None:
        source = """from a import f
if flag:
    from b import f
import importlib as lib
f()
lib.import_module(name)
getattr(obj, name)()
def run(lib): lib.action()
"""
        calls = [e for e in dependencies(source, "m.py") if e.kind == "call"]
        self.assertEqual(len(calls), 5)
        self.assertTrue(all(c.target is None for c in calls))

    def test_nested_and_package_imports(self) -> None:
        edges = dependencies("""from . import util
def run():
    def inner(): util.go()
    inner()
""", "pkg/__init__.py")
        self.assertEqual([e.target for e in edges], [
            "pkg.util", "pkg.util.go", "pkg.run.inner",
        ])
