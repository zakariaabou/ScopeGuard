from importlib.metadata import version

import typer

app = typer.Typer(no_args_is_help=True)


@app.callback(invoke_without_command=True)
def main(show_version: bool = typer.Option(False, "--version", is_eager=True)) -> None:
    """Inspect changes in a Python repository."""
    if show_version:
        typer.echo(f"ScopeGuard {version('scopeguard')}")
        raise typer.Exit()
