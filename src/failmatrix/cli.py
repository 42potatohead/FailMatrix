"""Command-line entry point for FailMatrix."""

from importlib.metadata import version as package_version

import typer

app = typer.Typer(
    help="FailMatrix is a foundation for GitHub pull request CI diagnostics.",
    no_args_is_help=True,
    add_completion=False,
)


@app.callback()
def main() -> None:
    """Expose FailMatrix commands as a command group."""


@app.command()
def version() -> None:
    """Show the installed FailMatrix version."""
    typer.echo(f"failmatrix {package_version('failmatrix')}")
