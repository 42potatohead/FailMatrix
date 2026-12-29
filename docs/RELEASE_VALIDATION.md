# Version 0.1.0 release validation

## End-to-end tests

The [shared PR fixture](../benchmarks/report_fixture.py) sends the CLI through mocked GitHub REST responses, a signed log redirect, log classification, cross-workflow grouping, baseline comparison, and report rendering. It expects one suspected regression, one pre-existing failure, and four failed-job occurrences across two workflows. Tests also check that credentials are absent from output and never sent to log storage.

Run the fixture and local benchmark from a checkout:

```sh
uv sync --locked
uv run --locked pytest tests/test_end_to_end.py
uv run --locked python benchmarks/benchmark_report.py --iterations 9
```

## Authenticated public GitHub sample

These read-only checks ran on 2026-12-26. GitHub authentication was available through the existing local Git credential manager and passed to the CLI in memory. No raw CI logs or signed download URLs were saved.

| Public source | Runs | Failed-job occurrences | Logs with content | Classification |
| --- | ---: | ---: | ---: | --- |
| [PyTorch PR #205133](https://github.com/pytorch/pytorch/pull/205133) | 6 | 1 | 1 | Unknown |
| [pandas PR #68423](https://github.com/pandas-dev/pandas/pull/68423) | 6 | 1 | 0 | Log unavailable |
| [pip PR #14389](https://github.com/pypa/pip/pull/14389) | 3 | 2 | 2 | Two unknown |
| [PyTorch workflow attempt](https://github.com/pytorch/pytorch/actions/runs/51942823384/attempts/2) | 1 | 1 | 1 | Test |
| [pip workflow attempt](https://github.com/pypa/pip/actions/runs/51960059745/attempts/1) | 1 | 1 | 1 | Unknown |
| [Additional pandas workflow attempt](https://github.com/pandas-dev/pandas/actions/runs/51932029479/attempts/1) | 1 | 1 | 0 | Log unavailable |

The successful downloads contained 508,594 UTF-8 bytes after sanitization, summed across invocations. The verification checked that the active credential was absent from CLI output and that checked log strings contained no ESC or CSI control characters.

The live sample yielded no supported failure groups or comparable baseline verdicts. Grouping and positive attribution were verified in the end-to-end fixture. The first pandas workflow sample exceeded a 115-second test timeout. For PR #68423, GitHub returned HTTP 302 for the failed-job log, but storage responded with HTTP 404 before the signed URL expired. FailMatrix retained the job and marked its log unavailable. These results do not estimate classifier accuracy or baseline availability across projects.

## Synthetic benchmark

Measured on Windows AMD64 with CPython 3.11.18, using one warm-up and nine measured iterations per case. Each case used two PR workflows and two exact-base workflows.

| Failed jobs | Format | Mock HTTP requests | Report bytes | Median | Range |
| ---: | --- | ---: | ---: | ---: | ---: |
| 4 | JSON | 24 | 11,483 | 101.3 ms | 95.4–114.8 ms |
| 4 | Markdown | 24 | 2,427 | 108.3 ms | 101.3–112.7 ms |
| 40 | JSON | 132 | 78,759 | 549.2 ms | 519.0–690.0 ms |
| 40 | Markdown | 132 | 16,493 | 555.5 ms | 527.2–621.0 ms |

The benchmark includes CLI parsing, synthetic request handling, evidence processing, and report rendering. It excludes process startup, network latency, API throttling, and real storage throughput. The fixture uses short logs, so these timings do not represent worst-case workload or memory usage.

## Distribution checks

The wheel and source archive for 0.1.0 were checked with Twine and the wheel was installed into a clean Python 3.11 environment and exercised outside the checkout. The artifacts use Core Metadata 2.4 for compatibility with Twine 6.2 while retaining the Apache-2.0 license declaration.

During this pre-release audit, the public PyPI lookup for `failmatrix` returned HTTP 404 at verification time. That lookup establishes only that no public listing was visible. This check predates publication. See the [0.1.1 published-wheel audit](POST_RELEASE_AUDIT.md) for current installation results.
