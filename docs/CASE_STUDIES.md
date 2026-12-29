# Real-world case studies

These are **historical validation observations**, not fresh GitHub runs for this document. GitHub logs can expire or become inaccessible, and rerunning the commands may yield different coverage. The saved local JSON reports and raw logs are excluded from this repository. Counts below describe the observed samples, not accuracy or performance across projects.

## PyTorch: repeated test failure in one workflow

Source: [PyTorch workflow 50650811245](https://github.com/pytorch/pytorch/actions/runs/50650811245), [PR 210483](https://github.com/pytorch/pytorch/pull/210483).

```sh
uv run --locked failmatrix ingest --format markdown https://github.com/pytorch/pytorch/actions/runs/50650811245
uv run --locked failmatrix ingest --format json https://github.com/pytorch/pytorch/actions/runs/50650811245 > pytorch-report.json
```

Historical post-fix validation reported seven failed jobs in **one supported group** for the repeated `TestPrecompilePackage` failure. The jobs spanned several Linux and Python configurations within that workflow. The supported match lets a reader inspect one failure signature while retaining links to all affected jobs; it does not establish why the test failed or whether the PR caused it.

Sanitized summary of the reported result (not a verbatim saved report):

```text
Source: PyTorch workflow 50650811245
Failed-job occurrences: 7
Supported failure groups: 1
Repeated test: TestPrecompilePackage
```

**Evidence limit:** An older saved pre-fix JSON report for this exact run contains seven downloaded failed-job logs but zero groups and `analysis_status: incomplete`. It demonstrates the original failure to group, not the post-fix result. The full post-fix report was not retained here for independent replay. A standalone workflow URL also lacks the PR-wide comparable baseline context needed for a PR regression verdict.

## pandas: repeated failures in a targeted retest

Source: [pandas PR 73243](https://github.com/pandas-dev/pandas/pull/73243).

```sh
uv run --locked failmatrix ingest --format markdown https://github.com/pandas-dev/pandas/pull/73243
uv run --locked failmatrix ingest --format json https://github.com/pandas-dev/pandas/pull/73243 > pandas-report.json
```

Historical **targeted workflow retesting** reported four failed jobs in one supported group. One verified job received a **suspected PR regression** verdict after comparison with a compatible passing base job. This verdict is an evidence-based suspicion, not proof of causation and not a verdict for every job in the group.

Sanitized summary of the reported result (not a verbatim saved report):

```text
Source: pandas PR 73243, targeted workflow retest
Failed-job occurrences in supported group: 4
Attribution: suspected PR regression for 1 verified job
```

The targeted view helped separate a repeated failure from four independent issues and identified a base comparison worth reviewing. **Evidence limit:** The targeted post-fix JSON and exact workflow/job links are not available in this checkout, so this page cannot independently verify the four occurrences or reproduce the base comparison. Full PR ingestion can discover a different set of workflows or stop at network and API limits. Missing logs, incompatible configuration, and incomplete baselines must remain inconclusive.

For reproducible offline examples of report structure and verdict rules, see the [end-to-end fixture](../benchmarks/report_fixture.py) and [release validation notes](RELEASE_VALIDATION.md). Review any generated report before sharing it; redaction cannot recognize every private value.
