# Optional Gemini PR review

The **Gemini advisory PR review** workflow reviews a bounded sample of a public
FailMatrix pull request targeting `main`. It posts a single GitHub comment-level
review with severity-ranked findings and changed file paths. Maintainers should
verify the findings before acting on them. The review is advisory and is not a
required CI check.

## Triggers and behavior

- Runs automatically via `pull_request_target` on `opened`, `synchronize`,
  `reopened`, and `ready_for_review` events targeting `main`, including external
  fork PRs. Automation takes effect once the workflow is on `main`.
- Retains manual `workflow_dispatch` by PR number under **Actions → Gemini
  advisory PR review → Run workflow** (requires repository write access).
- Skips draft PRs both in the workflow condition and in the review script.
- Cancels outdated runs for the same PR when newer commits arrive
  (`cancel-in-progress: true`).
- Skips posting a duplicate review when `github-actions[bot]` already posted a
  Gemini advisory review for the same head commit SHA (checking up to five pages
  of 100 reviews).
- Handles GitHub (`HTTP 403` rate-limit responses) and Gemini (`HTTP 429`) rate
  limits gracefully by emitting a workflow warning annotation and exiting `0`,
  keeping the check non-blocking.

## Maintainer setup

1. Create a Gemini API key in an eligible **unbilled Free Tier** project. Keep
   billing disabled. If free access is unavailable, leave the reviewer disabled.
   See [Gemini 3.5 Flash-Lite pricing and availability](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite).
2. In GitHub, create the `gemini-review` Actions environment. Allow deployments
   from the `main` branch only and store the key there as the environment secret
   `GEMINI_API_KEY`. The `gemini-review` environment currently has no required
   reviewers, so automatic runs proceed unattended; enabling required reviewers
   will pause automatic runs until a maintainer approves them.
3. Merge the workflow to `main` to enable automatic reviews, or dispatch it
   manually for an open PR number from the `main` branch.

## Evidence and limits

The workflow sends excerpts of public PR text, changed-file patches, up to three
same-repository issues referenced in the description, and the base revision of
up to four changed Python files from `src/` or `tests/`. Free Tier data may be
used to improve Google's products. See the [Gemini API terms](https://ai.google.dev/gemini-api/terms).

A run considers the first 12 changed files, with a 5,000-character limit per
patch and a 120,000-byte context cap. It makes one Gemini generation request with
a 1,400-token output cap, uses seven-second socket timeouts and a 100-second
process timeout, and has no retry or paid fallback. Reviews are skipped if the
head commit already has a bot advisory review, and cancelled if a newer commit
arrives. Check the workflow result before retrying after a network failure.

For `pull_request_target` and `workflow_dispatch`, the workflow checks out only
the trusted `main` commit (`github.sha`) with `persist-credentials: false` and
runs `python -I .github/scripts/gemini_review.py`. Contributor code is never
checked out or executed with privileged credentials, and PR metadata, diffs,
and linked issues are read through the GitHub API as untrusted evidence.
Gemini receives no tools or GitHub token. The only write is a comment-level
review tied to the verified head commit. Revision changes and non-rate-limit
API failures stop the run. GitHub and Gemini credentials are scoped to their
respective requests and API responses are omitted from error logs. Pattern
redaction is best effort.

Run the mocked tests locally with `uv run --locked pytest tests/test_gemini_review.py`.
The FailMatrix CLI and its installed dependencies are independent of this workflow.
