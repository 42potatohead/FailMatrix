from importlib.metadata import version

from typer.testing import CliRunner

from failmatrix.cli import app

runner = CliRunner()


def test_help_lists_version() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "Show the installed FailMatrix version." in result.output


def test_version_matches_installed_metadata() -> None:
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.output == f"failmatrix {version('failmatrix')}\n"


def test_analysis_command_is_unavailable_in_phase_one() -> None:
    result = runner.invoke(app, ["analyze"])

    assert result.exit_code == 2
    assert "No such command" in result.output
