# FailMatrix release procedure

Version **0.1.1** is currently published on PyPI (released 2026-12-28). See the
[v0.1.1 release](https://github.com/Mohit-25-tech/FailMatrix/releases/tag/v0.1.1)
and the [post-release audit](POST_RELEASE_AUDIT.md).

Version **0.1.2** is prepared on `release/v0.1.2` with version guards updated
in `.github/workflows/publish-pypi.yml` (`Publish v0.1.2 to PyPI`,
`publish-pypi-v0.1.2`, and `refs/tags/v0.1.2`). Before tagging and publishing:

1. Merge the reviewed `release/v0.1.2` PR into `main` after all required checks
   pass.
2. Manually authorize the exact `v0.1.2` tag in GitHub **Settings →
   Environments → `pypi` → Deployment branches and tags** (currently only tags
   `v0.1.0` and `v0.1.1` are allowed).
3. Optionally expand the **Protect Release Tags** ruleset (`30628967`) to also
   cover `refs/tags/v0.1.2` (and `refs/tags/v0.1.1`); currently that ruleset
   only includes `refs/tags/v0.1.0`.
4. After maintainer approval, tag the merged `main` commit as `v0.1.2`, push
   the tag, and manually dispatch `publish-pypi.yml` at `refs/tags/v0.1.2`.
   The build verifies `main` ancestry, package version, and both distributions
   before environment approval and OIDC publication.
5. Verify `failmatrix==0.1.2` from PyPI in a fresh environment, then update
   `CHANGELOG.md` and `README.md` with the published release date and link.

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
