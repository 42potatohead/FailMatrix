"""Read-only GitHub Actions evidence collection."""

import os
import re
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

import httpx

API = httpx.URL("https://api.github.com")
MAX_LOG_BYTES = 1024 * 1024
MAX_TOTAL_LOG_BYTES = 10 * MAX_LOG_BYTES
MAX_PAGES = 10
FAILED = {"failure", "timed_out", "startup_failure", "action_required"}
REDIRECTS = {301, 302, 303, 307, 308}


class GitHubError(Exception):
    """An ingestion error safe to display without URLs or response bodies."""

    def __init__(self, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Target:
    repository: str
    kind: str
    number: int
    attempt: int | None = None


@dataclass
class Job:
    metadata: dict[str, Any]
    log_status: str = "not_requested"
    log: str | None = field(default=None, repr=False)


@dataclass
class Attempt:
    number: int
    metadata: dict[str, Any]
    jobs: list[Job]


@dataclass
class Run:
    metadata: dict[str, Any]
    attempts: list[Attempt]


@dataclass
class Evidence:
    target: Target
    pull_request: dict[str, Any] | None = None
    runs: list[Run] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def parse_target(value: str) -> Target:
    """Accept canonical github.com PR and run links, including attempt links."""
    try:
        url = urlsplit(value)
    except ValueError:
        url = None
    if url and url.scheme == "https" and url.netloc.lower() == "github.com":
        match = re.fullmatch(
            r"/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+)/(pull|actions/runs)"
            r"/([1-9][0-9]{0,18})(?:/attempts/([1-9][0-9]{0,8}))?/?",
            url.path,
        )
        if match:
            owner, repo, route, number, attempt = match.groups()
            if repo not in {".", ".."} and (route != "pull" or attempt is None):
                return Target(
                    f"{owner}/{repo}",
                    "pr" if route == "pull" else "run",
                    int(number),
                    int(attempt) if attempt else None,
                )
    raise GitHubError("Expected an HTTPS github.com pull request or Actions run URL.")


def github_token() -> str | None:
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        token = os.environ.get(name, "").strip()
        if token:
            return token
    try:
        result = subprocess.run(
            ["gh", "auth", "token", "--hostname", "github.com"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            env={**os.environ, "GH_PROMPT_DISABLED": "1"},
        )
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return None
    return (result.stdout.strip() or None) if result.returncode == 0 else None


def _is_api(url: httpx.URL) -> bool:
    return (
        url.scheme == "https"
        and url.host == API.host
        and url.port in {None, 443}
        and not url.userinfo
    )


def _is_log_storage(url: httpx.URL) -> bool:
    return (
        url.scheme == "https"
        and url.port in {None, 443}
        and not url.userinfo
        and url.host.endswith(
            (".blob.core.windows.net", ".actions.githubusercontent.com")
        )
    )


def _check_status(response: httpx.Response, *, log: bool) -> None:
    status = response.status_code
    if status in {403, 429} and (
        status == 429
        or response.headers.get("x-ratelimit-remaining") == "0"
        or "retry-after" in response.headers
    ):
        wait = response.headers.get("retry-after", "")
        hint = f" Wait {wait} seconds." if wait.isascii() and wait.isdecimal() else ""
        raise GitHubError(f"GitHub rate limit reached. Try again later.{hint}")
    if log and status in {404, 410}:
        raise GitHubError("Job logs are unavailable or expired.", status=status)
    if status == 401:
        raise GitHubError(
            "GitHub rejected authentication. Check your token.", status=status
        )
    if status in {403, 404}:
        raise GitHubError(
            f"GitHub evidence was not accessible (HTTP {status}). "
            "Check repository access and Actions and Pull requests read permissions.",
            status=status,
        )
    if status != 200:
        raise GitHubError(f"GitHub returned HTTP {status}.", status=status)


class GitHubClient:
    def __init__(
        self,
        http: httpx.Client,
        token: str | None = None,
        *,
        request_budget: int | None = None,
    ) -> None:
        self._http = http
        self._token = token
        self._request_budget = request_budget

    def baseline_reader(self) -> "GitHubClient":
        return GitHubClient(self._http, self._token, request_budget=80)

    @contextmanager
    def _response(
        self, url: httpx.URL, *, log: bool = False
    ) -> Iterator[httpx.Response]:
        use_api = True
        try:
            for _ in range(6):
                use_api = use_api and _is_api(url)
                if not use_api and not (log and (_is_log_storage(url) or _is_api(url))):
                    raise GitHubError(
                        "GitHub returned an untrusted redirect or pagination URL."
                    )
                headers = {"Accept-Encoding": "identity"}
                if use_api:
                    headers.update(
                        {
                            "Accept": "application/vnd.github+json",
                            "User-Agent": "FailMatrix",
                            "X-GitHub-Api-Version": "2022-11-28",
                        }
                    )
                    if self._token:
                        headers["Authorization"] = f"Bearer {self._token}"
                request = httpx.Request("GET", url, headers=headers)
                if self._request_budget is not None:
                    if self._request_budget <= 0:
                        raise GitHubError("Baseline request budget exhausted.")
                    self._request_budget -= 1
                response = self._http.send(
                    request, stream=True, follow_redirects=False, auth=None
                )
                try:
                    if (
                        response.status_code in REDIRECTS
                        and "location" in response.headers
                    ):
                        url = url.join(response.headers["location"])
                        continue
                    _check_status(response, log=log)
                    yield response
                    return
                finally:
                    response.close()
        except (httpx.HTTPError, httpx.InvalidURL, UnicodeError):
            raise GitHubError(
                "GitHub or its log storage could not be reached."
            ) from None
        raise GitHubError("GitHub returned too many redirects.")

    def _page(self, url: httpx.URL) -> tuple[dict[str, Any], httpx.URL | None]:
        with self._response(url) as response:
            try:
                response.read()
                payload = response.json()
            except ValueError:
                raise GitHubError("GitHub returned invalid metadata.") from None
            if not isinstance(payload, dict):
                raise GitHubError("GitHub returned invalid metadata.")
            next_link = response.links.get("next")
            return payload, response.url.join(next_link["url"]) if next_link else None

    def _get(self, path: str) -> dict[str, Any]:
        return self._page(API.join(path))[0]

    def baseline_runs(self, repository: str, branch: str, sha: str) -> list[Run]:
        path = f"/repos/{repository}/actions/runs"
        url = API.join(path).copy_merge_params(
            {"branch": branch, "head_sha": sha, "event": "push", "per_page": 10}
        )
        payload, next_url = self._page(url)
        if next_url or payload.get("total_count", 0) > 10:
            raise GitHubError("Baseline run listing exceeded ten runs.")
        return [
            Run(item, [])
            for item in payload.get("workflow_runs", [])
            if item.get("head_sha") == sha
            and item.get("head_branch") == branch
            and item.get("event") == "push"
        ]

    def workflow_blob(self, repository: str, path: str, sha: str) -> str | None:
        if not re.fullmatch(r"\.github/workflows/[\w.-]+\.ya?ml", path):
            return None
        url = API.join(f"/repos/{repository}/contents/{path}").copy_merge_params(
            {"ref": sha}
        )
        payload, _ = self._page(url)
        return payload.get("sha") if payload.get("type") == "file" else None

    def baseline_attempts(self, repository: str, run: Run) -> list[Attempt]:
        latest = run.metadata.get("run_attempt")
        if not isinstance(latest, int) or not 1 <= latest <= 3:
            raise GitHubError(
                "Baseline run has missing attempt metadata or exceeds three attempts."
            )
        root = f"/repos/{repository}/actions/runs/{run.metadata['id']}"
        attempts = []
        for number in range(1, latest + 1):
            path = f"{root}/attempts/{number}"
            metadata = run.metadata if number == latest else self._get(path)
            notes: list[str] = []
            jobs = [Job(item) for item in self._list(f"{path}/jobs", "jobs", notes)]
            if notes:
                raise GitHubError("Baseline job listing was incomplete.")
            attempts.append(Attempt(number, metadata, jobs))
        return attempts

    def baseline_log(
        self, repository: str, job_id: int, limit: int
    ) -> tuple[bytes, str]:
        raw, status = self._log(
            f"/repos/{repository}/actions/jobs/{job_id}/logs", limit
        )
        return raw, status

    def log_text(self, raw: bytes) -> str:
        text = raw.decode("utf-8", errors="replace")
        return text.replace(self._token, "[redacted]") if self._token else text

    def _list(
        self, path: str, key: str, notes: list[str], **params: str
    ) -> Iterator[dict[str, Any]]:
        url = API.join(path).copy_merge_params({"per_page": 100, **params})
        for _ in range(MAX_PAGES):
            payload, next_url = self._page(url)
            yield from payload[key]
            if next_url is None:
                if payload.get("total_count", 0) >= 1000:
                    notes.append(f"GitHub may have capped the {key} listing.")
                return
            url = next_url
        notes.append(f"Stopped listing {key} after {MAX_PAGES} pages.")

    def _log(self, path: str, limit: int) -> tuple[bytes, str]:
        deadline = time.monotonic() + 30
        with self._response(API.join(path), log=True) as response:
            if (
                response.headers.get("content-encoding", "identity").lower()
                != "identity"
            ):
                return b"", "unsupported_encoding"
            data = bytearray()
            chunks = (
                (response.content,)
                if response.is_stream_consumed
                else response.iter_raw()
            )
            for chunk in chunks:
                if time.monotonic() > deadline:
                    return bytes(data), "timed_out"
                remaining = limit - len(data)
                data.extend(chunk[:remaining])
                if len(chunk) > remaining:
                    return bytes(data), "truncated"
            return bytes(data), "downloaded"

    def collect(self, target: Target) -> Evidence:
        try:
            return self._collect(target)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            raise GitHubError("GitHub returned unexpected evidence metadata.") from None

    def _collect(self, target: Target) -> Evidence:
        evidence = Evidence(target)
        root = f"/repos/{target.repository}"
        if target.kind == "run":
            runs = [self._get(f"{root}/actions/runs/{target.number}")]
            refs = {ref["number"] for ref in runs[0].get("pull_requests") or []}
            if len(refs) == 1:
                try:
                    evidence.pull_request = self._get(f"{root}/pulls/{refs.pop()}")
                except GitHubError as error:
                    if error.status not in {403, 404}:
                        raise
                    evidence.notes.append(f"Associated PR: {error}")
        else:
            pr = self._get(f"{root}/pulls/{target.number}")
            evidence.pull_request = pr
            runs = self._pr_runs(root, pr, evidence)
            if not runs:
                evidence.notes.append(
                    "No associated workflow runs were found for the current PR."
                )
        if evidence.pull_request is not None:
            for branch in ("head", "base"):
                if not isinstance(evidence.pull_request[branch]["sha"], str):
                    raise GitHubError(
                        "GitHub did not provide the PR head and base SHAs."
                    )
        remaining = MAX_TOTAL_LOG_BYTES
        for metadata in runs:
            run = Run(metadata, [])
            evidence.runs.append(run)
            latest = metadata["run_attempt"]
            if target.attempt is not None and target.attempt > latest:
                raise GitHubError("The requested workflow attempt does not exist.")
            if metadata["status"] != "completed":
                evidence.notes.append(
                    f"Run {metadata['id']} is incomplete; evidence may change."
                )
            attempts = [target.attempt] if target.attempt else range(1, latest + 1)
            run_path = f"{root}/actions/runs/{metadata['id']}"
            for number in attempts:
                path = f"{run_path}/attempts/{number}"
                try:
                    attempt_metadata = metadata if number == latest else self._get(path)
                    jobs = list(self._list(f"{path}/jobs", "jobs", evidence.notes))
                except GitHubError as error:
                    if error.status not in {403, 404, 410}:
                        raise
                    evidence.notes.append(
                        f"Run {metadata['id']} attempt {number}: {error}"
                    )
                    continue
                attempt = Attempt(number, attempt_metadata, [])
                run.attempts.append(attempt)
                for item in jobs:
                    job = Job(item)
                    attempt.jobs.append(job)
                    if (
                        item["status"] != "completed"
                        or item["conclusion"] not in FAILED
                    ):
                        continue
                    if remaining <= 0:
                        job.log_status = "budget_exhausted"
                        continue
                    try:
                        raw, job.log_status = self._log(
                            f"{root}/actions/jobs/{item['id']}/logs",
                            min(MAX_LOG_BYTES, remaining),
                        )
                    except GitHubError as error:
                        if error.status not in {401, 403, 404, 410}:
                            raise
                        job.log_status = "unavailable"
                        evidence.notes.append(f"Job {item['id']}: {error}")
                        continue
                    remaining -= len(raw)
                    job.log = self.log_text(raw)
        return evidence

    def _pr_runs(
        self, root: str, pr: dict[str, Any], evidence: Evidence
    ) -> list[dict[str, Any]]:
        # The base repository owns pull_request runs even when the head is a fork.
        # The merge SHA can differ from the head SHA for merge-ref executions.
        head = pr["head"]["sha"]
        merge = pr.get("merge_commit_sha")
        matches = {}
        for sha in dict.fromkeys(sha for sha in (head, merge) if sha):
            for run in self._list(
                f"{root}/actions/runs", "workflow_runs", evidence.notes, head_sha=sha
            ):
                refs = run.get("pull_requests") or []
                if refs:
                    associated = any(ref.get("number") == pr["number"] for ref in refs)
                else:
                    associated = run["head_sha"] == sha and run["event"] in {
                        "pull_request",
                        "pull_request_target",
                    }
                    fork = pr["head"].get("repo")
                    run_head = run.get("head_repository")
                    if fork and run_head and sha == head:
                        associated = associated and fork["id"] == run_head["id"]
                if associated:
                    matches[run["id"]] = run
        return list(matches.values())
