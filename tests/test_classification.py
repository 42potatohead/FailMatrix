from pathlib import Path

import pytest

from failmatrix.classification import classify_log

FIXTURES = Path(__file__).parent / "fixtures"


def test_pytest_exception_outranks_displayed_source_assertion():
    log = (FIXTURES / "pytest_source_context_failure.log").read_text(encoding="utf-8")
    result = classify_log(log, "downloaded")
    without_source = classify_log(
        log.replace("        assert cached_zone_data\n", ""), "downloaded"
    )
    assert result.category == "test"
    assert result.primary_test_id == "test_download_timezone_data"
    assert (
        result.message == "urllib.error.HTTPError: HTTP Error 503: Backend unavailable"
    )
    assert result.fingerprint == without_source.fingerprint


def test_prefers_evidence_from_the_matching_runner_step():
    log = (
        "##[group]Run pytest\n"
        "##[endgroup]\n"
        "FAILED tests/test_cli.py::test_arg - AssertionError: bad\n"
        "##[group]Run Build\n"
        "##[endgroup]\n"
        "fatal error: compiler failed\n"
    )

    result = classify_log(log, "downloaded", "Build")

    assert result.category == "build"
    assert result.message == "fatal error: compiler failed"
    assert result.failed_step == "Build"
    assert result.primary_test_id is None
    assert (
        result.fingerprint
        == classify_log("fatal error: compiler failed", "downloaded").fingerprint
    )


@pytest.mark.parametrize(
    "prefix",
    [
        "",
        "##[group]Run pytest\n##[endgroup]\n",
        "::group::Run Build\n::endgroup::\n",
        "##[group]Run pytest\n##[group]Run Build\n##[endgroup]\n##[endgroup]\n",
    ],
)
def test_unverified_step_boundaries_do_not_label_evidence(prefix):
    log = "FAILED tests/test_cli.py::test_arg - AssertionError: bad\n"
    result = classify_log(prefix + log, "downloaded", "Build")
    assert result.message == "AssertionError: bad"
    assert result.failed_step is None
    assert result.fingerprint == classify_log(log, "downloaded").fingerprint


def test_extracts_test_context_and_python_trace():
    log = (FIXTURES / "pytest_failure.log").read_text(encoding="utf-8")
    result = classify_log(log, "downloaded")
    assert result.category == "test"
    assert result.test_ids == ("tests/test_cart.py::test_checkout",)
    assert result.exception_type == "AssertionError"
    assert result.message == "AssertionError: expected 200, got 503"
    assert result.failed_step == "Run pytest -q"
    assert result.stack_trace[0] == "Traceback (most recent call last):"
    assert "test_cart.py" in result.stack_trace[1]


def test_extracts_dependency_failure_and_javascript_trace():
    log = (FIXTURES / "npm_ci_failure.log").read_text(encoding="utf-8")
    result = classify_log(log, "downloaded")
    assert result.category == "dependency"
    assert result.exception_type == "Error"
    assert result.message == "Error: Cannot find module '@example/compiler'"
    assert len(result.stack_trace) == 2
    assert result.failed_step == "Run npm ci"


@pytest.mark.parametrize(
    ("line", "category"),
    [
        ("FAILED tests/test_math.py::test_add - AssertionError: 2 != 3", "test"),
        ("src/main.cpp:8:4: error: use of undeclared identifier 'x'", "build"),
        ("ERROR: No matching distribution found for demo", "dependency"),
        ("curl: Could not resolve host: packages.example", "network"),
        ("OSError: [Errno 28] No space left on device", "resource"),
        ("##[error]The operation timed out", "timeout"),
        ("src/main.py:4:1: F401 imported but unused", "lint"),
        (
            "src/main.ts(12,4): error TS2322: Type 'string' is not assignable",
            "typecheck",
        ),
        ("Error: invalid configuration syntax", "configuration"),
        ("PermissionError: [Errno 13] Permission denied", "permission"),
        ("##[error]Unexpected service state", "unknown"),
    ],
)
def test_classifies_supported_failure_categories(line, category):
    result = classify_log(line, "downloaded")
    assert result.category == category
    assert len(result.fingerprint) == 64


def test_ignores_warning_retry_and_exit_wrappers():
    log = "\n".join(
        (
            "##[warning]Network is unreachable",
            "WARNING: Retrying after connection refused",
            "main.c:4:2: warning: unknown option",
            "Retrying connection refused",
            "src.js:20 warning use let no-var",
            "##[error]Process completed with exit code 1.",
            "Error: command failed with exit code 1",
        )
    )
    result = classify_log(log, "downloaded", "install")
    assert result.category is None
    assert result.fingerprint is None
    assert result.failed_step == "install"


@pytest.mark.parametrize(
    "status", ["unavailable", "budget_exhausted", "unsupported_encoding"]
)
def test_missing_or_unsupported_data_remains_unclassified(status):
    result = classify_log(None, status, "test")
    assert result.evidence_status == status
    assert result.category is None
    assert result.fingerprint is None
    assert result.failed_step == "test"


def test_truncation_classifies_complete_lines_only():
    log = "AssertionError: expected a value\nPermissionError: per"
    result = classify_log(log, "truncated")
    assert result.evidence_status == "truncated"
    assert result.category == "test"
    assert classify_log("PermissionError: per", "truncated").category is None
    assert (
        classify_log("Error:\0payload", "downloaded").evidence_status
        == "unsupported_content"
    )


def test_fingerprint_ignores_ansi_timestamps_runner_paths_and_trace_line_offsets():
    log = (FIXTURES / "pytest_failure.log").read_text(encoding="utf-8")
    changed = (
        log.replace("2026-12-26", "2026-12-27")
        .replace("/shop/shop/", "/alternate/alternate/")
        .replace("line 42", "line 108")
        .replace("AssertionError", "\x1b[31mAssertionError\x1b[0m")
    )
    original = classify_log(log, "downloaded").fingerprint
    assert original
    assert classify_log(changed, "downloaded").fingerprint == original
    assert (
        classify_log(log.replace("got 503", "got 500"), "downloaded").fingerprint
        != original
    )
    assert (
        classify_log(
            log.replace("test_checkout", "test_save"), "downloaded"
        ).fingerprint
        != original
    )


def test_extracts_go_and_unittest_cases():
    go = "--- FAIL: TestCreate/negative (0.00s)\n    item_test.go:7: assertion failed"
    unittest = (
        "FAIL: test_create (tests.test_items.ItemTests)\n"
        "AssertionError: expected one item"
    )
    assert classify_log(go, "downloaded").test_ids == ("TestCreate/negative",)
    assert classify_log(go.splitlines()[0], "downloaded").category == "test"
    assert classify_log(unittest, "downloaded").test_ids == (
        "test_create (tests.test_items.ItemTests)",
    )


def test_diagnostic_fingerprints_normalize_path_separators_and_line_offsets():
    windows = classify_log(
        r"pkg\module.py:9: error: Incompatible types [assignment]", "downloaded"
    )
    linux = classify_log(
        "pkg/module.py:19: error: Incompatible types [assignment]", "downloaded"
    )
    dot_relative = classify_log(
        "./pkg/module.py:42:3: error: Incompatible types [assignment]", "downloaded"
    )
    runner_win = classify_log(
        r"D:\a\org\repo\pkg\module.py:5: error: Incompatible types [assignment]",
        "downloaded",
    )
    assert windows.category == "typecheck"
    assert windows.message == r"pkg\module.py:9: error: Incompatible types [assignment]"
    assert linux.message == "pkg/module.py:19: error: Incompatible types [assignment]"
    assert windows.fingerprint == linux.fingerprint == dot_relative.fingerprint
    assert runner_win.fingerprint == linux.fingerprint

    ts_win = classify_log(
        r"src\main.ts(12,4): error TS2322: Type 'string' is not assignable",
        "downloaded",
    )
    ts_linux = classify_log(
        "src/main.ts(28,10): error TS2322: Type 'string' is not assignable",
        "downloaded",
    )
    assert ts_win.category == "typecheck"
    assert ts_win.fingerprint == ts_linux.fingerprint
    assert (
        ts_win.message
        == r"src\main.ts(12,4): error TS2322: Type 'string' is not assignable"
    )

    win_drive_paren = classify_log(
        r"C:\repo\src\main.ts(12,4): error TS2322: Type 'string' is not assignable",
        "downloaded",
    )
    win_drive_colon = classify_log(
        "C:/repo/src/main.ts:28:10: error TS2322: Type 'string' is not assignable",
        "downloaded",
    )
    assert win_drive_paren.category == "typecheck"
    assert win_drive_paren.fingerprint == win_drive_colon.fingerprint
    assert (
        win_drive_paren.message
        == r"C:\repo\src\main.ts(12,4): error TS2322: Type 'string' is not assignable"
    )

    call_a = classify_log("test_api.Client(7) returned HTTP 403", "downloaded")
    call_b = classify_log("test_api.Client(8) returned HTTP 403", "downloaded")
    assert call_a.category == "permission" and call_b.category == "permission"
    assert call_a.fingerprint is not None and call_b.fingerprint is not None
    assert call_a.fingerprint != call_b.fingerprint

    distinct_file = classify_log(
        "pkg/other.py:19: error: Incompatible types [assignment]", "downloaded"
    )
    distinct_code = classify_log(
        "pkg/module.py:19: error: Incompatible types [arg-type]", "downloaded"
    )
    distinct_msg = classify_log(
        "pkg/module.py:19: error: Different mismatch [assignment]", "downloaded"
    )
    assert (
        len(
            {
                linux.fingerprint,
                distinct_file.fingerprint,
                distinct_code.fingerprint,
                distinct_msg.fingerprint,
            }
        )
        == 4
    )


def test_classify_log_fast_path_preserves_failures_in_large_and_ansi_logs():
    header = (
        "2026-12-28T12:00:00Z ##[group]Run pytest\n"
        "FAILED tests/test_mod.py::test_case_0 - AssertionError: expected 1 got 2\n"
    )
    pad = (
        "INFO progress step running ok value=42 "
        "path=/home/runner/work/repo/repo/src/a.py\n"
    )
    large = header + pad * 2000
    result = classify_log(large, "downloaded")
    assert result.category == "test"
    assert result.primary_test_id == "tests/test_mod.py::test_case_0"
    assert result.exception_type == "AssertionError"

    # ANSI escape inside a keyword must still be classified after stripping ANSI.
    ansi_split = "src/app.c:10:2: \x1b[31mer\x1b[0mror: undeclared identifier\n"
    ansi_result = classify_log(ansi_split, "downloaded")
    assert ansi_result.category == "build"

    # Diagnostic lines with only a colon-line-col code (no "error" word) still classify.
    ruff_line = "src/app.py:12:5: E501 Line too long\n"
    assert classify_log(ruff_line, "downloaded").category == "lint"

    # Error markers wrapping a pytest failure still extract the test ID.
    marked = "##[error]FAILED tests/test_mod.py::test_case_1 - ValueError: boom\n"
    marked_result = classify_log(marked, "downloaded")
    assert marked_result.category == "test"
    assert marked_result.primary_test_id == "tests/test_mod.py::test_case_1"
