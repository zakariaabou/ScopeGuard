from scopeguard.graph.builder import build
from scopeguard.graph.cycles import cycles
from scopeguard.graph.impact import propagate


def test_recursive_groups_and_callers() -> None:
    graph = build({"m.py": """
def z(): a()
def a(): z()
def rec(): rec()
def outer(): z()
"""})
    assert cycles(graph) == cycles(graph) == [["m.a", "m.z"], ["m.rec"]]
    result = propagate(graph, ["m.a"])
    assert result.path("m.outer") == ["m.outer", "m.z", "m.a"]
    assert propagate(graph, ["m.rec"]).path("m.rec") == ["m.rec"]
