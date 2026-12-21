from scopeguard.graph.builder import build
from scopeguard.graph.impact import propagate


def test_reverse_paths_and_multiple_roots() -> None:
    graph = build({"shop.py": """
def tax(): pass
def total(): tax()
def checkout(): total()
def user(): pass
"""})
    impact = propagate(graph, ["shop.tax"])
    assert impact.path("shop.checkout") == ["shop.checkout", "shop.total", "shop.tax"]
    assert "shop.user" not in impact.next_step
    mixed = propagate(graph, ["shop.tax", "shop.total", "shop.total", "removed"])
    assert len(mixed.next_step) == 4
    assert mixed.path("shop.checkout") == ["shop.checkout", "shop.total"]
    assert mixed.path("removed") == ["removed"]
