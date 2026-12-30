# 5. Human approval is a pull-request merge

**Status:** accepted · **Date:** 2026-12-08

## Context
"A person reviews the AI draft" is easy to say and easy to skip. The review needs to be enforced and leave a record.

## Decision
The weekly workflow (`.github/workflows/steering-pack.yml`) never publishes. It pulls live data, has Claude Code draft the pack, runs the grounding gate, and opens a pull request. CODEOWNERS requires the PMO lead's approval. Only the merge triggers publishing to Confluence and the dashboard refresh.

## Consequences
- Every published pack has an audit trail: the data pulled, the draft, the check result, who approved it and when.
- Editing a draft is just a commit on the PR; the gate reruns on publish.
- Pull requests opened with the workflow's `GITHUB_TOKEN` don't trigger other workflows (a GitHub rule), so the gate runs inside the drafting workflow and again before publishing.
- A pull request that only renders `docs/index.html` again with `python render.py` is a change to the page and not a new approval of a pack. It is rendered from files already committed, the narrative has to be the one the build wrote, and its grounding check is worked out again, so merging it approves how the page looks and cannot publish or replace a pack. Added 2026-12-30.
