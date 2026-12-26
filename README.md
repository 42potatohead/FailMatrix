# FailMatrix

FailMatrix is an open-source, local-first Python CLI project for diagnosing GitHub pull request CI failures. The planned MVP will group repeated failures, compare them with base-branch evidence, and generate local diagnostic reports.

FailMatrix can collect GitHub Actions evidence directly from a pull request or workflow run. Failure grouping, base-branch comparison, and diagnostic reports are planned in the [roadmap](docs/ROADMAP.md).

## Quick start

From a local checkout, with Python 3.11 or later and [uv](https://docs.astral.sh/uv/):

```sh
uv sync --locked
uv run --locked failmatrix --help
uv run --locked failmatrix version
```

## Collect GitHub Actions evidence

```sh
uv run --locked failmatrix ingest https://github.com/OWNER/REPO/pull/123
uv run --locked failmatrix ingest https://github.com/OWNER/REPO/actions/runs/456
uv run --locked failmatrix ingest --json https://github.com/OWNER/REPO/actions/runs/456 > evidence.json
```

FailMatrix uses `GH_TOKEN`, then `GITHUB_TOKEN`, then the active `gh` login for github.com. Without credentials it tries anonymous access. Use `--anonymous` to bypass local credentials for public metadata. GitHub can require authentication for job logs even when the repository is public. For a fine-grained token, grant read access to Actions and Pull requests on the target repository.

PR ingestion searches the base repository for runs associated with the current head and available merge SHA, including runs GitHub omits from the PR list on fork workflows. GitHub may omit associations or runs created for other commits. Run URLs collect available attempts, and an `/attempts/N` suffix selects one attempt. Incomplete runs return the evidence available at collection time. Listings stop at ten pages per query and indicate when a limit may have hidden results.

The default output summarizes collection. Use `--json` to retain metadata and any downloaded failed-job logs locally. Downloads are capped at 1 MiB per job and 10 MiB per invocation. The evidence records truncated, unavailable, and skipped logs. Treat JSON files as private when they contain private metadata or CI logs.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development checks and [LICENSE](LICENSE) for the Apache 2.0 license.
