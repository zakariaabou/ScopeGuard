from importlib.metadata import version

import typer

app = typer.Typer(no_args_is_help=True)


@app.callback(invoke_without_command=True)
def main(show_version: bool = typer.Option(False, "--version", is_eager=True)) -> None:
    """Inspect changes in a Python repository."""
    if show_version:
        typer.echo(f"ScopeGuard {version('scopeguard')}")
        raise typer.Exit()


@app.command()
def diff(base: str = "main") -> None:
    """List committed changes since the common ancestor with BASE."""
    from pathlib import Path

    from .git.diff import changed_files

    try:
        for change in changed_files(Path.cwd(), base):
            prefix = f"{change.old_path} -> " if change.old_path else ""
            typer.echo(f"{change.status}  {prefix}{change.path}")
    except (ValueError, OSError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def lines(path: str, base: str = "main") -> None:
    """Show old and new line ranges for one file as JSON."""
    import json
    from dataclasses import asdict
    from pathlib import Path

    from .git.parser import changed_ranges

    try:
        hunks = changed_ranges(Path.cwd(), base, path)
        typer.echo(json.dumps([asdict(h) for h in hunks]))
    except (ValueError, OSError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def changes(base: str = "main") -> None:
    """Report changed Python symbols in the merge base and HEAD."""
    import json
    from pathlib import Path

    from .analysis.changes import changes as collect

    try:
        root = Path.cwd()
        from .git.diff import git

        repo = Path(git(root, "rev-parse", "--show-toplevel").decode().strip())
        typer.echo(json.dumps(collect(repo, base)))
    except (ValueError, OSError, SyntaxError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def graph() -> None:
    """Summarize dependencies in committed Python files at HEAD."""
    import json

    from .graph.builder import build, repository, snapshot, summary
    from .graph.cycles import cycles

    try:
        repo = repository()
        network = build(snapshot(repo, "HEAD"), repo / ".scopeguard/ast")
        typer.echo(json.dumps({**summary(network), "cycles": cycles(network),
                               "cache": network.graph["metrics"]}))
    except (ValueError, OSError, SyntaxError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def analyze(base: str = "main") -> None:
    """Preview static impact. Pytest imports the working tree during collection."""
    import json

    from .graph.analyze import analyze as preview
    from .graph.builder import repository

    try:
        typer.echo(json.dumps(preview(repository(), base)))
    except (ValueError, OSError, SyntaxError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def baseline() -> None:
    """Run the full pytest suite and measure Python symbols per test."""
    import sqlite3
    from pathlib import Path

    from .graph.builder import repository, snapshot
    from .history import clean_head, fingerprints, save
    from .runner.measure import measure

    try:
        repo = repository()
        if repo != Path.cwd():
            raise ValueError("Run baseline from the repository root")
        sha = clean_head(repo)
        status, hits = measure(repo)
        if status:
            raise typer.Exit(status)
        if clean_head(repo) != sha:
            raise ValueError("HEAD changed during measurement")
        save(repo / ".scopeguard/history.db", sha, hits, fingerprints(snapshot(repo, sha)))
        typer.echo(f"Stored {len(hits)} tests at {sha}")
    except (ValueError, OSError, SyntaxError, sqlite3.Error) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def run(base: str = "main", dry_run: bool = False) -> None:
    """Select tests against BASE and optionally execute them."""
    import json
    import sqlite3
    from time import perf_counter

    from .graph.builder import repository
    from .runner.execute import execute
    from .selection import plan

    start = perf_counter()
    try:
        repo = repository()
        selected = plan(repo, base)
        typer.echo(json.dumps({"selected": selected, "count": len(selected),
                               "analysis_seconds": perf_counter() - start}))
        if dry_run:
            return
        if not selected:
            typer.echo("No tests selected. Pytest was not started for execution.")
            return
        status, elapsed = execute(repo, list(selected))
        typer.echo(json.dumps({"pytest_seconds": elapsed, "exit_code": status}))
        raise typer.Exit(status)
    except (ValueError, OSError, SyntaxError, sqlite3.Error) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def explain(base: str = "main", output: str = typer.Option("terminal", "--format")) -> None:
    """Explain every decision as terminal text, JSON or HTML without running tests."""
    from .graph.builder import repository
    from .selection import explain as decisions

    try:
        typer.echo(decisions(repository(), base).render(output))
    except (ValueError, OSError, SyntaxError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
