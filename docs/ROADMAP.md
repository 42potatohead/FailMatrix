# Roadmap

## MVP scope

Given a GitHub pull request, retrieve GitHub Actions failure evidence, group repeated failure signatures, compare them with available evidence from the PR's base branch, and generate a local diagnostic report. Distinguish matching evidence, differing evidence, and insufficient evidence. Preserve references to the source runs and jobs so users can verify findings.

## Architecture

Typer provides the CLI and Rich handles terminal presentation. A dedicated HTTPX adapter will perform read-only GitHub API calls. Standard-library dataclasses will represent evidence, signatures, comparison results, and report data as those features land. Normalization, grouping, and comparison will be testable without network access. Reports will be rendered locally from the diagnostic results.

## Phases

1. **Project foundation.** Package the CLI, provide help and version, and establish checks and contributor documentation.
2. **Evidence collection.** Resolve a PR and its base branch and retrieve bounded GitHub Actions failure evidence through read-only API calls.
3. **Log intelligence.** Parse and classify individual failed-job logs, extract supporting evidence, and produce deterministic fingerprints.
4. **Failure grouping.** Group exact, supported fingerprints within a PR revision and retain each occurrence with source references.
5. **Regression attribution.** Compare supported failure groups against bounded, comparable CI evidence at the PR base revision and expose verdicts with source references.

6. **Reporting and security.** Render terminal, Markdown, and JSON reports with evidence, coverage limits, and next steps. Redact credentials and sanitize untrusted content before analysis and rendering.

7. **Release preparation.** Validate the PR-to-report workflow, benchmark reproducible cases, and verify installation and distribution artifacts for version 0.1.0. See [release validation](RELEASE_VALIDATION.md) for results and known limits.

The MVP is local-first, with no mandatory LLM, database server, frontend, Docker, or cloud infrastructure. GitHub writes, automated fixes, and non-GitHub CI providers are outside the MVP.
