from scopeguard.selection import select


def test_union_keeps_every_reason_and_deduplicates():
    nodes = ["static", "dynamic", "both", "new", "file.py::test_a", "unrelated"]
    history = {node: set() for node in nodes if node != "new"}
    history["dynamic"] = history["both"] = {"tax"}
    result = select(nodes + ["both"], {"static", "both"}, history, {"tax"}, {"file.py"})
    assert result == {
        "static": ["static dependency"],
        "dynamic": ["historical coverage"],
        "both": ["static dependency", "historical coverage"],
        "new": ["new test"],
        "file.py::test_a": ["modified test file"],
    }
    assert select(["unchanged"], set(), {"unchanged": set()}, set(), set()) == {}
