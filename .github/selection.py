"""Evaluate the PR merge commit and preserve pytest's exit status."""

import os
from pathlib import Path

from scopeguard.git.diff import merge_base
from scopeguard.report import Decision, Report
from scopeguard.runner.discovery import discover
from scopeguard.runner.execute import execute
from scopeguard.selection import explain


def main():
    repo = Path.cwd()
    base = os.environ["BASE_SHA"]
    try:
        merge_base(repo, base)
    except ValueError:
        report = Report([
            Decision(case.nodeid, True, ["missing Git history"], [], [])
            for case in discover(repo)
        ])
    else:
        report = explain(repo, base)
    output = repo / ".scopeguard/report.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report.render("json"), encoding="utf-8")
    selected = list(report.selected())
    summary = f"Selected {len(selected)} of {len(report.decisions)} tests"
    print(summary, flush=True)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as stream:
        print(f"## ScopeGuard\n\n{summary}", file=stream)
    return execute(repo, selected)[0]


if __name__ == "__main__":
    raise SystemExit(main())
