from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass

import networkx as nx


@dataclass
class Impact:
    # Each affected caller points one step closer to a changed symbol.
    next_step: dict[str, str | None]

    def path(self, caller: str) -> list[str]:
        result = [caller]
        while (target := self.next_step[result[-1]]) is not None:
            result.append(target)
        return result


def propagate(graph: nx.DiGraph, roots: Iterable[str]) -> Impact:
    queue = deque(sorted(set(roots)))
    links: dict[str, str | None] = dict.fromkeys(queue)
    while queue:
        target = queue.popleft()
        if target not in graph:
            continue
        for caller in sorted(graph.predecessors(target)):
            if caller not in links:
                links[caller] = target
                queue.append(caller)
    return Impact(links)
