# FailMatrix 0.1.0 public beta

The first release uses package version `0.1.0` and Git tag `v0.1.0`. The beta label describes the support level. The distribution version is `0.1.0`.

Before authorizing a release, confirm the release commit is on `main`, CI is green, and the version, changelog, wheel, and source archive agree. The publishing workflow runs only when manually dispatched for `v0.1.0`; it checks the tag version and commit ancestry before building and checking its own artifacts.

Configure a GitHub Actions environment named `pypi` with required approval, disable self-review where available, and restrict deployments to the `v0.1.0` tag. Protect that tag with a repository ruleset that restricts creation and prevents updates and deletion. In PyPI, configure a [pending trusted publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) for the first upload with these values:

| Field | Value |
| --- | --- |
| PyPI project | `failmatrix` |
| GitHub owner | `Mohit-25-tech` |
| Repository | `FailMatrix` |
| Workflow filename | `publish-pypi.yml` |
| Environment | `pypi` |

The build job has read-only repository access. The separate, environment-gated publish job uses GitHub OIDC with `id-token: write` and needs no PyPI token secret. The first trusted upload creates the PyPI project if PyPI accepts the name. Review the [release validation results](RELEASE_VALIDATION.md) before approval.
