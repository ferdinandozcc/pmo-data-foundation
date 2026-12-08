# Steering packs

Each weekly pack arrives here as a pull request from the [Weekly steering pack](../.github/workflows/steering-pack.yml) workflow.

1. **Draft.** Claude Code runs in GitHub Actions, reads `data/facts.json` and drafts the pack following [`AGENT_PROMPT.md`](AGENT_PROMPT.md). Before saving, it checks its own draft through the repo's MCP server.
2. **Check.** `check_packs.py` fails the run if the pack quotes a number or date that isn't in the facts, leaves out an off-track or at-risk initiative, or misses the top risk.
3. **Approve.** The workflow opens a pull request. A person reviews it and merges it; CODEOWNERS makes that approval required.
4. **Publish.** Merging publishes the pack to Confluence and refreshes the dashboard.

Without an API key the workflow uses the deterministic template instead of Claude, and the same check applies.

`2026-11-27-example.md` is a sample pack that passes the check.
