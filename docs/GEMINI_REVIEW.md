# Optional Gemini PR review

The **Gemini advisory PR review** workflow reviews a bounded sample of a public
FailMatrix pull request. It posts a single GitHub review with severity-ranked
findings and changed file paths. Maintainers should verify the findings before
acting on them. The review is optional and is not a required CI check.

## Maintainer setup

1. Create a Gemini API key in an eligible **unbilled Free Tier** project. Keep
   billing disabled. If free access is unavailable, leave the reviewer disabled.
   See [Gemini 3.5 Flash-Lite pricing and availability](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite).
2. In GitHub, create the `gemini-review` Actions environment. Allow deployments
   from the `main` branch only and store the key there as the environment secret
   `GEMINI_API_KEY`. Use environment approvals if your repository requires them.
3. Once the workflow is on `main`, open **Actions → Gemini advisory PR review →
   Run workflow**, select `main`, and enter the open PR number. GitHub requires
   repository write access to dispatch the workflow.

## Evidence and limits

Review the PR and linked issues for sensitive material before dispatching. The
workflow sends excerpts of public PR text, changed-file patches, up to three
same-repository issues referenced in the description, and the base revision of
up to four changed Python files from `src/` or `tests/`. Free Tier data may be
used to improve Google's products. See the [Gemini API terms](https://ai.google.dev/gemini-api/terms).

A run considers the first 12 changed files, with a 5,000-character limit per
patch and a 120,000-byte context cap. It makes one Gemini generation request with
a 1,400-token output cap, uses seven-second socket timeouts and a 100-second
process timeout, and has no retry or paid fallback. A re-dispatch can post another
review. Check the workflow result before retrying after a network failure.

The workflow checks out only the dispatched `main` commit. PR data is read
through the GitHub API and treated as untrusted evidence. Gemini receives no
tools or GitHub token. The only write is a comment-level review tied to the
verified head commit. Quota errors, revision changes and API failures stop the
run. GitHub and Gemini credentials are scoped to their respective requests and
API responses are omitted from error logs. Pattern redaction is best effort.

Run the mocked tests locally with `uv run --locked pytest tests/test_gemini_review.py`.
The FailMatrix CLI and its installed dependencies are independent of this workflow.
