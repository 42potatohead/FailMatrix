# FailMatrix release procedure

Version **0.1.2** was released on PyPI on 2026-12-29. Its wheel was
independently installed from PyPI with a cold cache and exercised outside the
checkout. See the
[v0.1.2 release](https://github.com/Mohit-25-tech/FailMatrix/releases/tag/v0.1.2),
[PyPI listing](https://pypi.org/project/failmatrix/0.1.2/), and the previous
[v0.1.1 post-release audit](POST_RELEASE_AUDIT.md).

The `pypi` environment currently authorizes exact tags `v0.1.0`, `v0.1.1`, and
`v0.1.2`. Note that the **Protect Release Tags** ruleset (`30628967`)
currently only covers `refs/tags/v0.1.0`; expand it to cover `refs/tags/v0.1.1`
and `refs/tags/v0.1.2` as well if desired.

For a future patch, update the version, lockfile, and changelog together with
the hard-coded version references in `.github/workflows/publish-pypi.yml`: the
workflow name (`Publish vX.Y.Z to PyPI`), `concurrency.group`
(`publish-pypi-vX.Y.Z`), and the `jobs.build.if` tag guard
(`refs/tags/vX.Y.Z`). Preserve existing tag protections and authorize the new
tag in the `pypi` environment. Merge the reviewed commit through the required
checks and run the validations in [CONTRIBUTING.md](../CONTRIBUTING.md). After
release approval, dispatch `publish-pypi.yml` at the matching tag. Verify the
new version from PyPI in a fresh environment.

The OpenSSF Scorecard workflow reports advisory results in its Actions job
summary on main updates, weekly, or on manual dispatch. CodeRabbit, Copilot
and the advisory Gemini review are optional. Maintainers merge through PRs
after the required CI, dependency review and CodeQL checks pass.
