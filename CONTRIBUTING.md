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
