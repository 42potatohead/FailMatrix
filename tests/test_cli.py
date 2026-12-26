import json
from importlib.metadata import version

from typer.testing import CliRunner

from failmatrix import cli
from failmatrix.cli import app
from failmatrix.github import Attempt, Evidence, Job, Run

runner = CliRunner()


def test_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "Show the installed FailMatrix version." in result.output
    assert "ingest" in result.output


def test_version_matches_installed_metadata() -> None:
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.output == f"failmatrix {version('failmatrix')}\n"


def test_analysis_command_is_unavailable() -> None:
    result = runner.invoke(app, ["analyze"])

    assert result.exit_code == 2
    assert "No such command" in result.output


def test_ingest_rejects_invalid_url_before_reading_credentials(monkeypatch) -> None:
    def unexpected():
        raise AssertionError("invalid input must not read credentials")

    monkeypatch.setattr(cli, "github_token", unexpected)
    result = runner.invoke(app, ["ingest", "https://other.example/org/repo/pull/1"])
    assert result.exit_code == 1
    assert "Expected an HTTPS github.com" in result.stderr


def test_ingest_json_is_machine_readable(monkeypatch) -> None:
    def collect(self, target):
        return Evidence(target, notes=["No associated workflow runs."])

    monkeypatch.setattr(cli.GitHubClient, "collect", collect)
    result = runner.invoke(
        app,
        ["ingest", "--anonymous", "--json", "https://github.com/org/repo/pull/12"],
    )
    assert result.exit_code == 0
    assert json.loads(result.stdout)["target"]["number"] == 12
    assert json.loads(result.stdout)["notes"] == ["No associated workflow runs."]


def test_ingest_classifies_downloaded_logs_without_classifying_missing_logs(
    monkeypatch,
):
    def collect(self, target):
        jobs = [
            Job({"id": 123}, "downloaded", "AssertionError: expected a result"),
            Job(
                {"id": 124, "steps": [{"name": "Compile", "conclusion": "failure"}]},
                "unavailable",
            ),
        ]
        return Evidence(target, runs=[Run({}, [Attempt(1, {}, jobs)])])

    monkeypatch.setattr(cli.GitHubClient, "collect", collect)
    args = ["ingest", "--anonymous", "https://github.com/org/repo/actions/runs/1"]
    result = runner.invoke(app, [*args, "--json"])
    assert result.exit_code == 0
    first, second = json.loads(result.stdout)["runs"][0]["attempts"][0]["jobs"]
    assert first["classification"]["category"] == "test"
    assert first["classification"]["fingerprint"]
    assert second["classification"]["category"] is None
    assert second["classification"]["failed_step"] == "Compile"

    summary = runner.invoke(app, args)
    assert summary.exit_code == 0
    assert "Job 123: test (downloaded)" in summary.stdout
    assert "Job 124: insufficient evidence (unavailable)" in summary.stdout
