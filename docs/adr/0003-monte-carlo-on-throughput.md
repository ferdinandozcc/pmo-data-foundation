# 3. Forecast with Monte Carlo on throughput, not story points

**Status:** accepted · **Date:** 2026-11-26

## Context
Date commitments built from story-point velocity assume estimates are accurate and stable. In practice the variance in delivery comes from interruptions, support load and dependencies, which points don't see.

## Decision
For each initiative, sample the owning team's real throughput (items finished per sprint, last 8 sprints) 5,000 times to simulate how many sprints the remaining items need. Report P50 (coin flip), P85 (the date to commit to) and the probability of meeting the target date. Scenarios scale throughput by a factor (`what_if` in the MCP server).

## Consequences
- No estimation meeting is needed to forecast; teams keep estimating if it helps them plan, but the forecast doesn't depend on it.
- Assumes the near future looks like the recent past. Early-warning signals (`pmo/signals.py`) flag when throughput drops so the forecast's assumption is visible.
- Seeded random generator: the same data gives the same forecast, so CI can check outputs.
