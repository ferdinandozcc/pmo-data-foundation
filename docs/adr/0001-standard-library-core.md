# 1. The core is standard-library Python

**Status:** accepted · **Date:** 2026-11-26

## Context
A PMO tool usually ends up running somewhere with locked-down dependencies (a shared CI runner, a finance laptop, a regulated environment). Every dependency is a review and an upgrade cycle.

## Decision
`pmo/` (data model, metrics, Monte Carlo, steering pack, dashboard) and `connectors/` use only the standard library. Optional extras are opt-in: `anthropic` for the model-written narrative (`.[llm]`), `mcp` for the MCP server (`.[mcp]`), and dev tools.

## Consequences
- `python build.py` runs on any Python 3.11+ with nothing installed.
- The HTTP client is 60 lines of `urllib` with retries and timeouts (`connectors/http.py`) instead of `requests`. That is a cost, accepted once.
- The dashboard is hand-built HTML, not a charting library. Fine for this size; a real deployment would put the same data into Power BI or Looker Studio (the data files are the contract).
