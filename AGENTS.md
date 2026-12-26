# FailMatrix development rules

Use Python 3.11+, uv, src-layout packaging, Typer, Rich, HTTPX, standard-library dataclasses, pytest, and Ruff. Update and commit uv.lock with dependency changes. Use the installed CLI entry point for smoke checks.

The [roadmap](docs/ROADMAP.md) defines the MVP and phase boundaries. Phase 1 ends with help and version. Add GitHub access, dataclass models, grouping, comparison, and reporting only in their respective phases.

Keep GitHub access read-only and analysis local. Keep HTTP calls in the GitHub adapter and diagnostic rules independent from network and terminal rendering. Use sanitized fixtures and deterministic tests. Avoid mandatory LLMs, database servers, frontends, Docker, and cloud infrastructure.

Run the checks in [CONTRIBUTING.md](CONTRIBUTING.md) before handing off changes. Keep documentation aligned with shipped behavior. Obtain approval before pushing, publishing, or merging.
