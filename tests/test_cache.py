from scopeguard.graph.builder import build
from scopeguard.graph.impact import propagate


def signature(graph):
    return (dict(graph.nodes(data=True)), list(graph.edges(data=True)),
            graph.graph["risks"], graph.graph["unresolved"],
            propagate(graph, ["a.tax"]).next_step)


def test_cached_graph_tracks_edits_moves_and_deletions(tmp_path):
    files = {"a.py": "def tax(): pass", "b.py": "from a import tax\ndef pay(): tax()"}
    cold = build(files, tmp_path)
    warm = build(files, tmp_path)
    assert signature(cold) == signature(warm)
    assert cold.graph["metrics"]["misses"] == warm.graph["metrics"]["hits"] == 2
    for graph in (cold, warm):
        assert graph.graph["metrics"]["seconds"] >= 0
    files["b.py"] = "def pay(): print(1)"
    edited = build(files, tmp_path)
    assert edited.graph["metrics"]["hits"] == 1
    assert signature(edited) == signature(build(files))
    assert "b.pay" not in propagate(edited, ["a.tax"]).next_step
    files["c.py"] = files.pop("b.py")
    moved = build(files, tmp_path)
    assert signature(moved) == signature(build(files))
    assert "c.pay" in moved and "b.pay" not in moved
    del files["a.py"]
    assert signature(build(files, tmp_path)) == signature(build(files))


def test_corrupt_entry_is_rebuilt(tmp_path):
    files = {"sample.py": "def f(): pass"}
    expected = signature(build(files, tmp_path))
    next(tmp_path.glob("*.json")).write_bytes(b"broken")
    recovered = build(files, tmp_path)
    assert signature(recovered) == expected
    assert recovered.graph["metrics"]["misses"] == 1
    assert build(files, tmp_path).graph["metrics"]["hits"] == 1
