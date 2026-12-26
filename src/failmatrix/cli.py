"""Command-line entry point for FailMatrix."""

import json
from dataclasses import asdict
from importlib.metadata import version as package_version
from typing import Annotated

import httpx
import typer

from failmatrix.classification import Classification, classify_log
from failmatrix.github import GitHubClient, GitHubError, Job, github_token, parse_target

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


def _classify_job(job: Job) -> Classification:
    failed_step = next(
        (
            step["name"]
            for step in job.metadata.get("steps") or []
            if step.get("conclusion") in {"failure", "timed_out"} and step.get("name")
        ),
        None,
    )
    return classify_log(job.log, job.log_status, failed_step)


@app.command()
def ingest(
    url: Annotated[
        str, typer.Argument(help="GitHub pull request or Actions workflow run URL.")
    ],
    json_output: Annotated[
        bool,
        typer.Option(
            "--json",
            help="Write evidence, downloaded logs and classifications as JSON.",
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
        payload = asdict(evidence)
        for run, record in zip(evidence.runs, payload["runs"], strict=True):
            for attempt, item in zip(run.attempts, record["attempts"], strict=True):
                for job, job_record in zip(attempt.jobs, item["jobs"], strict=True):
                    if job.log_status != "not_requested":
                        job_record["classification"] = asdict(_classify_job(job))
        typer.echo(json.dumps(payload, ensure_ascii=True))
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
    for job in jobs:
        if job.log_status != "not_requested":
            classification = _classify_job(job)
            category = classification.category or "insufficient evidence"
            typer.echo(f"Job {job.metadata['id']}: {category} ({job.log_status})")
    for note in evidence.notes:
        typer.echo(note, err=True)
