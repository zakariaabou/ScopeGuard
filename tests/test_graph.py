from scopeguard.graph.builder import build, summary


def test_graph_keeps_isolates_and_relation_types() -> None:
    sources = {"b.py": "def tax(): pass\ndef idle(): pass",
               "a.py": "from b import tax\ndef pay(): tax()\ntax()"}
    graph = build(sources)
    assert graph.degree("b.idle") == 0
    assert graph["a"]["b.tax"]["relations"] == {"import", "call"}
    assert graph["a.pay"]["b.tax"]["relations"] == {"call"}
    assert summary(graph) == {"modules": 2, "nodes": 5, "edges": 2, "unresolved": 0}
    assert summary(build(dict(reversed(sources.items())))) == summary(graph)
