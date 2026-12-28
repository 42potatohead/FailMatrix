# Contributing

Use Python 3.11 or later and uv. Make changes on a feature branch. Keep pull requests focused on the current phase in the [roadmap](docs/ROADMAP.md) and include tests for changed behavior.

From a checkout, install the locked development dependencies, then run the installed CLI entry point and checks:

```sh
uv sync --locked
uv run --locked failmatrix --version
uv run --locked failmatrix --help
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
uv build
```

For a focused diagnostic example, run `uv run --locked pytest tests/test_end_to_end.py`. The fixture uses mocked HTTP responses, so it needs no GitHub token. Keep API access in the GitHub adapter, diagnostic rules independent of rendering, and reports honest about missing evidence. Include the commands and results in your pull request.

## Good first contributions

These are small areas to investigate, subject to a focused issue and tests:

- Add sanitized parser fixtures for an unsupported Python test runner, preserving an unknown result when the log lacks enough evidence.
- Add a regression case for an incomplete workflow or unavailable job log and verify the report explains the gap.
- Improve wording for one confusing diagnostic next step using an existing report fixture, without changing its verdict.
- Clarify a documentation example or command after reproducing it locally.

Start with a [bug report](.github/ISSUE_TEMPLATE/bug_report.md) or [feature request](.github/ISSUE_TEMPLATE/feature_request.md) describing the exact case. Read the [code of conduct](CODE_OF_CONDUCT.md) before participating.

Use synthetic or sanitized fixtures. Remove credentials and private CI data from issues and pull requests. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## CI and required merge checks

For pull requests into `main`, configure the branch ruleset to require `quality`,
`dependency-review`, `analyze` (CodeQL), and all six `Tests (OS, Python)` checks.
The Linux jobs use `ubuntu-latest` with Python 3.11, 3.12, 3.13 and 3.14.
Windows uses `windows-latest` with 3.11 and 3.14. Select the exact check names
from GitHub after their first run. Enable the dependency graph for dependency
review and use advanced setup for CodeQL. The dependency review job checks PR
dependency changes reported by GitHub and fails on moderate or higher severity.

Linux 3.11 runs the full suite under coverage and displays missing lines. The
minimum statement coverage is 92% across the installed package. The quality
job runs Ruff, mypy across all source modules, a distribution build, strict
Twine checks, and an installation of the wheel in a fresh environment outside
the checkout. To reproduce the additional checks locally, run:

```sh
uv run --locked coverage run -m pytest
uv run --locked coverage report
uv run --locked mypy
uv build
uv run --locked twine check --strict dist/*
```

Dependabot checks uv dependencies and pinned Actions weekly. Review its PRs
through the same checks. Keep fork workflow tokens read-only and disable the repository options to send
write tokens or secrets to fork pull requests. Require approval for all
external contributors so fork PR workflows wait for maintainer approval before
executing; see the [CI approval guide](docs/CI_APPROVAL.md) for the exact
repository setting, review checklist, and preserved required checks. CI runs on
ordinary pull requests with hosted runners and disables persisted checkout
credentials. CodeQL scans Python source without a build step and requests
security event upload permission. Only the separate manual tag
publishing job uses the PyPI environment and OIDC. Configure its environment
protections as described in the [release procedure](docs/RELEASING.md).

Advisory Gemini reviews run automatically on public PRs targeting `main` and
can also be dispatched manually by maintainers from Actions.
Setup, data sharing and usage limits are documented in the
[Gemini review guide](docs/GEMINI_REVIEW.md).
