"""Shared deterministic PR-to-report cases for tests and release benchmarks."""

import json
import os
from unittest.mock import patch

import httpx
from typer.testing import CliRunner

from failmatrix.cli import app

PR_URL = "https://github.com/example/project/pull/42"
ROOT = "/repos/example/project"
HEAD, BASE, MERGE = ("1" * 40, "2" * 40, "3" * 40)
TOKEN = "ghp_synthetic_example_not_a_credential"
LOG_SECRET = "synthetic-password-value"


def _run(run_id, sha, workflow, event):
    return {
        "id": run_id,
        "head_sha": sha,
        "head_branch": "main" if event == "push" else "feature",
        "event": event,
        "status": "completed",
        "conclusion": "failure",
        "run_attempt": 1,
        "workflow_id": workflow,
        "name": f"Workflow {workflow}",
        "path": f".github/workflows/workflow-{workflow}.yml",
        "pull_requests": []
        if event == "push"
        else [
            {
                "number": 42,
                "head": {"sha": HEAD},
                "base": {"sha": BASE},
            }
        ],
    }


def _job(run_id, index):
    baseline = run_id >= 20
    status = "success" if baseline and index % 2 == 0 else "failure"
    return {
        "id": run_id * 1000 + index,
        "name": f"tests (case {index}, Python 3.11)",
        "labels": ["ubuntu-latest"],
        "status": "completed",
        "conclusion": status,
        "started_at": "2026-01-01T08:00:00Z" if baseline else "2026-01-01T12:00:00Z",
        "completed_at": "2026-01-01T09:00:00Z" if baseline else "2026-01-01T13:00:00Z",
        "steps": [{"number": 1, "name": "Run tests", "conclusion": status}],
    }


def run_case(jobs_per_workflow=2, output_format="json"):
    """Run the CLI in process with synthetic HTTP responses."""
    requests = 0

    def handler(request):
        nonlocal requests
        requests += 1
        assert request.method == "GET"
        path = request.url.path
        if request.url.host == "release-fixtures.blob.core.windows.net":
            assert "authorization" not in request.headers
            assert "cookie" not in request.headers
            index = int(path.rsplit("/", 1)[-1])
            case = "checkout" if index % 2 == 0 else "export"
            log = (
                "\x1b[32m##[group]Run pytest\x1b[0m\n"
                f"FAILED tests/test_cart.py::test_{case} - "
                "AssertionError: expected value\n"
                f"Authorization: Bearer {TOKEN}\nPASSWORD={LOG_SECRET}\n"
            )
            return httpx.Response(200, text=log)

        assert request.url.host == "api.github.com"
        assert request.headers["authorization"] == f"Bearer {TOKEN}"
        if path == f"{ROOT}/pulls/42":
            return httpx.Response(
                200,
                json={
                    "number": 42,
                    "head": {"sha": HEAD},
                    "base": {"sha": BASE, "ref": "main"},
                    "merge_commit_sha": MERGE,
                },
            )
        if path == f"{ROOT}/actions/runs":
            sha = request.url.params["head_sha"]
            if sha == BASE:
                assert request.url.params["branch"] == "main"
                items = [_run(20, BASE, 1, "push"), _run(21, BASE, 2, "push")]
            elif sha == HEAD:
                items = [
                    _run(10, HEAD, 1, "pull_request"),
                    _run(11, HEAD, 2, "pull_request"),
                ]
            else:
                assert sha == MERGE
                items = []
            return httpx.Response(
                200, json={"workflow_runs": items, "total_count": len(items)}
            )
        if path.startswith(f"{ROOT}/contents/"):
            assert request.url.params["ref"] in {BASE, MERGE}
            return httpx.Response(200, json={"type": "file", "sha": "a" * 40})
        if path.endswith("/attempts/1/jobs"):
            run_id = int(path.split("/")[-4])
            jobs = [_job(run_id, index) for index in range(jobs_per_workflow)]
            return httpx.Response(200, json={"jobs": jobs, "total_count": len(jobs)})
        if path.endswith("/logs"):
            job_id = int(path.split("/")[-2])
            return httpx.Response(
                302,
                headers={
                    "Location": f"https://release-fixtures.blob.core.windows.net/{job_id}?sig=fixture"
                },
            )
        raise AssertionError(f"Unexpected fixture path: {path}")

    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    with (
        patch("failmatrix.cli.httpx.Client", return_value=client),
        patch.dict(os.environ, {"GH_TOKEN": TOKEN}),
    ):
        result = CliRunner().invoke(app, ["ingest", "--format", output_format, PR_URL])
    if result.exception is not None:
        raise result.exception
    assert result.exit_code == 0
    assert TOKEN not in result.output
    assert LOG_SECRET not in result.output
    assert "sig=fixture" not in result.output
    assert "\x1b" not in result.output
    return result.stdout, requests


def rerun_report(latest_conclusion, suffix=""):
    run_path = f"{ROOT}/actions/runs/10"
    first = _run(10, HEAD, 1, "push")
    responses = {
        run_path: {**first, "run_attempt": 2, "conclusion": latest_conclusion},
        f"{run_path}/attempts/1": first,
        f"{run_path}/attempts/1/jobs": {"jobs": [_job(10, 0)]},
        f"{run_path}/attempts/2/jobs": {"jobs": []},
    }

    def handler(request):
        if request.url.path == f"{ROOT}/actions/jobs/10000/logs":
            return httpx.Response(200, content=b"FAILED test_cart.py - AssertionError")
        return httpx.Response(200, json=responses[request.url.path])

    url = "https://github.com/example/project/actions/runs/10" + suffix
    client = httpx.Client(transport=httpx.MockTransport(handler))
    with (
        patch("failmatrix.cli.httpx.Client", return_value=client),
        patch.dict(os.environ, {"GH_TOKEN": TOKEN}),
    ):
        result = CliRunner().invoke(app, ["ingest", "--json", url])
    assert result.exit_code == 0
    return json.loads(result.stdout)


def test_direct_failed_attempt_keeps_latest_passing_run_result():
    report = rerun_report("success", "/attempts/1")
    assert [a["number"] for a in report["runs"][0]["attempts"]] == [1]
    assert report["summary"]["failed_attempt_count"] == 1
    assert report["summary"]["failed_run_count"] == 0
    assert report["summary"]["failed_runs_without_checks"] == 0


def test_earlier_failed_checks_do_not_cover_a_rerun_without_jobs():
    summary = rerun_report("startup_failure")["summary"]
    assert summary["failed_check_count"] == 1
    assert summary["failed_attempt_count"] == 2
    assert summary["failed_run_count"] == 1
    assert summary["failed_runs_without_checks"] == 1
    assert summary["workflow_failures_without_jobs"][0]["attempt"] == 2
    assert summary["analysis_status"] == "incomplete"


def test_direct_link_cannot_supply_checks_for_a_later_failed_attempt():
    summary = rerun_report("failure", "/attempts/1")["summary"]
    assert summary["failed_attempt_count"] == 1
    assert summary["failed_runs_without_checks"] == 1
    assert summary["workflow_failures_without_jobs"] == []
    assert summary["analysis_status"] == "incomplete"


def test_pr_ingestion_to_structured_attribution_report():
    output, requests = run_case()
    payload = json.loads(output)
    assert requests == 24
    assert payload["summary"]["failed_check_count"] == 4
    assert payload["summary"]["log_status_counts"] == {"downloaded": 4}
    groups = payload["grouping"]["groups"]
    assert {group["category"] for group in groups} == {"test"}
    assert len(groups) == 2
    assert all(group["occurrence_count"] == 2 for group in groups)
    verdicts = {item["verdict"]: item for item in payload["attribution"]["verdicts"]}
    assert verdicts.keys() == {
        "suspected PR regression",
        "observed pre-existing failure",
    }
    ref = verdicts["observed pre-existing failure"]["baselines"][0]
    assert ref["excerpt"] == "AssertionError: expected value"
    assert ref["url"].startswith("https://github.com/example/project/actions/runs/")
    assert "[redacted]" in payload["runs"][0]["attempts"][0]["jobs"][0]["log"]


def test_pr_ingestion_to_markdown_and_terminal_reports():
    terminal, _ = run_case(output_format="terminal")
    markdown, _ = run_case(output_format="markdown")
    for output in (terminal, markdown):
        assert "Failed checks observed: 4" in output
        assert "observed pre-existing failure" in output
        assert "suspected PR regression" in output
        assert "Next step" in output
    assert markdown.startswith("# FailMatrix CI report")
    assert "[Baseline](https://github.com/example/project/actions/runs/" in markdown
