# FailMatrix release procedure

Version 0.1.1 was released on 2026-12-28. Its wheel was independently installed
from PyPI and exercised outside the checkout. See the [release](https://github.com/Mohit-25-tech/FailMatrix/releases/tag/v0.1.1)
and the [post-release audit](POST_RELEASE_AUDIT.md).

For a future patch, update the version, lockfile, changelog and exact publishing
tag together. Preserve existing tag protections and authorize the new tag in the
pypi environment. Merge the reviewed commit through the required checks and run
the validations in [CONTRIBUTING.md](../CONTRIBUTING.md). After release approval,
dispatch publish-pypi.yml at the matching tag. The build checks main ancestry,
package version and both distributions before environment approval and OIDC
publication. Verify the new version from PyPI in a fresh environment.

The OpenSSF Scorecard workflow reports advisory results in its Actions job
summary on main updates, weekly, or on manual dispatch. CodeRabbit, Copilot
and the manual Gemini review are optional. Maintainers merge through PRs
after the required CI, dependency review and CodeQL checks pass.
