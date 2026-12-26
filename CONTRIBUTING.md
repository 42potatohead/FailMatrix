# Contributing

Use Python 3.11 or later and uv. Make changes on a feature branch. Keep pull requests focused on the current phase in the [roadmap](docs/ROADMAP.md) and include tests for changed behavior.

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
uv build
```

Use synthetic or sanitized fixtures. Remove credentials and private CI data from issues and pull requests. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
