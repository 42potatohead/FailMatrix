"""Command-line entry point for FailMatrix."""

import json
from dataclasses import asdict
from importlib.metadata import version as package_version
from typing import Annotated

import httpx
import typer

from failmatrix.github import GitHubClient, GitHubError, github_token, parse_target

app = typer.Typer(
    help="Collect GitHub Actions evidence for pull request CI diagnostics.",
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


@app.command()
def ingest(
    url: Annotated[
        str, typer.Argument(help="GitHub pull request or Actions workflow run URL.")
    ],
    json_output: Annotated[
        bool,
        typer.Option(
            "--json", help="Write evidence as JSON, including downloaded logs."
        ),
    ] = False,
    anonymous: Annotated[
        bool,
        typer.Option(
            "--anonymous", help="Ignore local credentials for public API reads."
        ),
    ] = False,
) -> None:
    """Collect workflow metadata and failed job logs without changing GitHub."""
    try:
        target = parse_target(url)
        token = None if anonymous else github_token()
        with httpx.Client(timeout=10) as http:
            evidence = GitHubClient(http, token).collect(target)
    except GitHubError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from None

    if json_output:
        typer.echo(json.dumps(asdict(evidence), ensure_ascii=True))
        return
    if evidence.pull_request:
        pr = evidence.pull_request
        typer.echo(
            f"PR #{pr['number']}  head {pr['head']['sha']}  base {pr['base']['sha']}"
        )
    attempts = [attempt for run in evidence.runs for attempt in run.attempts]
    jobs = [job for attempt in attempts for job in attempt.jobs]
    typer.echo(
        f"Collected {len(evidence.runs)} runs, {len(attempts)} attempts, "
        f"{len(jobs)} jobs."
    )
    for status in sorted({job.log_status for job in jobs} - {"not_requested"}):
        count = sum(job.log_status == status for job in jobs)
        typer.echo(f"Logs {status.replace('_', ' ')}: {count}")
    for note in evidence.notes:
        typer.echo(note, err=True)
