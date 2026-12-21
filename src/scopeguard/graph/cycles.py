import networkx as nx


def cycles(graph: nx.DiGraph) -> list[list[str]]:
    """Return recursive groups, not every possible path through each group."""
    return sorted(
        sorted(group)
        for group in nx.strongly_connected_components(graph)
        if len(group) > 1 or graph.has_edge(first := next(iter(group)), first)
    )
