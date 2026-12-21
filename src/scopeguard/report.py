import json
from dataclasses import asdict, dataclass
from html import escape


@dataclass(frozen=True)
class Decision:
    nodeid: str
    selected: bool
    reasons: list[str]
    path: list[str]
    covered: list[str]


@dataclass
class Report:
    decisions: list[Decision]

    def selected(self) -> dict[str, list[str]]:
        return {d.nodeid: d.reasons for d in self.decisions if d.selected}

    def render(self, output: str) -> str:
        total = len(self.decisions)
        count = sum(d.selected for d in self.decisions)
        totals = {"collected": total, "selected": count, "skipped": total - count}
        if output == "json":
            return json.dumps({"totals": totals, **asdict(self)}, indent=2)
        title = f"{count}/{total} selected, {total - count} skipped"
        rows = []
        for decision in self.decisions:
            evidence = list(decision.reasons)
            if decision.path:
                evidence.append(" -> ".join(decision.path))
            if decision.covered:
                evidence.append("covered " + ", ".join(decision.covered))
            status = "SELECT" if decision.selected else "SKIP"
            rows.append((status, decision.nodeid, " | ".join(evidence)))
        if output == "terminal":
            return "\n".join([title, *("  ".join(row) for row in rows)])
        if output != "html":
            raise ValueError("Choose terminal, json or html")
        body = "".join(
            "<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>"
            for row in rows
        )
        return (
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>ScopeGuard</title>'
            '<style>body{font:16px system-ui;margin:3em}td,th{padding:.6em;text-align:left;'
            'border-bottom:1px solid #ccc}th{background:#143454;color:white}</style>'
            f"<h1>ScopeGuard</h1><p>{title}</p><table><thead><tr><th>Decision</th>"
            f"<th>Test</th><th>Evidence</th></tr></thead><tbody>{body}</tbody></table></html>"
        )
