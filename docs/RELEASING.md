# Preparing FailMatrix 0.1.1

The patch includes the checkout parsing security fix and the contributor changes
listed in the [changelog](../CHANGELOG.md). Before authorizing a tag, merge
the reviewed release changes into main, verify its required checks, and confirm
that the package metadata, installed CLI, wheel and source archive agree on
0.1.1. Run the validations in [CONTRIBUTING.md](../CONTRIBUTING.md).

Keep the existing v0.1.0 release-tag ruleset and PyPI deployment policy.
The pypi environment also allows the exact v0.1.1 tag and requires maintainer
approval. For an authorized release, use the reviewed main commit and manually
dispatch publish-pypi.yml at refs/tags/v0.1.1. The build verifies the commit's
ancestry and package version, then checks both distributions with strict Twine.

Confirm the PyPI trusted publisher is configured for project failmatrix,
owner Mohit-25-tech, repository FailMatrix, workflow publish-pypi.yml and
environment pypi. Only the environment-gated publish job requests an OIDC
token. After publication, verify both artifacts and install the exact version
from PyPI in a clean environment.

The OpenSSF Scorecard workflow reports advisory results in its Actions job
summary on main updates, weekly, or on manual dispatch. CodeRabbit, Copilot
and the manual Gemini review are optional. Maintainers merge through PRs
after the required CI, dependency review and CodeQL checks pass.
