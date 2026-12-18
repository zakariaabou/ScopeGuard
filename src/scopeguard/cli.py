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
