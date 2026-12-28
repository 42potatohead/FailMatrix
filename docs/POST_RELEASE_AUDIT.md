# FailMatrix 0.1.1 published-wheel audit

The audit installed the exact wheel from the public PyPI index with a cold cache
and binary-only resolution into a fresh Windows CPython 3.11.18 environment.
Dependency checks passed. Outside the checkout, both version commands printed
`failmatrix 0.1.1`; top-level and ingest help worked. An invalid host, an
unsupported format, and an anonymous request for a nonexistent PR each exited
with status 1. The missing PR produced an HTTP 404 diagnostic.

## Live sample

These are individual observations, not estimates of accuracy or throughput.
The CLI used local GitHub authentication. Up to three CLI processes ran at
once with a 110-second external limit each. The targeted pandas follow-up had
120 seconds. Reports were inspected in memory.

| Source | Format | Observed result |
| --- | --- | --- |
| [PyTorch workflow](https://github.com/pytorch/pytorch/actions/runs/50650811245) | JSON | Seven downloaded job logs, seven test classifications, one supported group, zero ungrouped. Attribution inconclusive. Reprocessing the older saved logs with the wheel independently grouped all seven. |
| [pandas PR 73243](https://github.com/pandas-dev/pandas/pull/73243) | JSON | The external watchdog stopped collection at 110 seconds without a complete report. |
| [scikit-learn workflow](https://github.com/scikit-learn/scikit-learn/actions/runs/52322219011) | JSON | Two downloaded logs, one limited to the failed step. One test classification formed a supported group; the other job had insufficient evidence. Attribution inconclusive. |
| [Click workflow](https://github.com/pallets/click/actions/runs/48371594464) | Markdown | Two downloaded logs and one supported group across both failed checks. Report marked incomplete. |
| [FailMatrix PR 23](https://github.com/Mohit-25-tech/FailMatrix/pull/23) | Terminal | Zero failed checks or groups in collected evidence. |

## Offline and source checks

With the published wheel imported from site-packages outside the checkout, 98
tests passed across ingestion, end-to-end rendering, attribution, stabilization
and security. The synthetic PR fixture exercises comparable passing and matching
failed baselines. The adapter fixtures exercise oversized and interrupted
downloads, permission errors and rate limits. Historical pandas attribution
is described in the [case studies](CASE_STUDIES.md).

On the release source, 141 tests passed with 92.25% statement coverage. Ruff
lint and formatting, mypy, distribution builds and strict Twine checks passed.
GitHub listed zero open CodeQL and Dependabot alerts at inspection time.
Security tests exercise redirect credential isolation and redaction. Those
checks do not guarantee every sensitive string is recognized.

The source review identified gaps in evidence presentation, option validation,
handling of exhausted budgets and exact-size streamed logs, and counting runs
across attempts. Follow-up issues [25](https://github.com/Mohit-25-tech/FailMatrix/issues/25),
[26](https://github.com/Mohit-25-tech/FailMatrix/issues/26),
[27](https://github.com/Mohit-25-tech/FailMatrix/issues/27),
[28](https://github.com/Mohit-25-tech/FailMatrix/issues/28) and
[29](https://github.com/Mohit-25-tech/FailMatrix/issues/29) contain the
acceptance criteria. Issue 26 has since been resolved on `main` by merged
[PR 30](https://github.com/Mohit-25-tech/FailMatrix/pull/30); the other
follow-up issues remain open (after the published 0.1.1 wheel). Peak
report-construction memory already has an
[open issue](https://github.com/Mohit-25-tech/FailMatrix/issues/15).
