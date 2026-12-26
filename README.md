# FailMatrix

FailMatrix is an open-source, local-first Python CLI project for diagnosing GitHub pull request CI failures. The planned MVP will group repeated failures, compare them with base-branch evidence, and generate local diagnostic reports.

Phase 1 provides an installable CLI with help and version commands. CI analysis and reporting are planned in the [roadmap](docs/ROADMAP.md).

## Quick start

From a local checkout, with Python 3.11 or later and [uv](https://docs.astral.sh/uv/):

```sh
uv sync --locked
uv run --locked failmatrix --help
uv run --locked failmatrix version
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development checks and [LICENSE](LICENSE) for the Apache 2.0 license.
