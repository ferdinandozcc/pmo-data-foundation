# 6. Live sources where possible, recorded history where not

**Status:** accepted · **Date:** 2026-12-08

## Context
Forecasts need months of history. A Jira sandbox created today can't have it: Jira sets created and resolved dates itself. Jenkins and LaunchDarkly accounts aren't available for a public demo.

## Decision
| Source | Mode | What it provides |
|---|---|---|
| Recorded dataset | always | 20 sprints of history for a fictional core-insurance vendor |
| Jira Cloud | **live** when `JIRA_*` secrets are set | current state of every open item (status, estimate, team, work stream, epic), overlaid on the history; new issues created in Jira are added; data gaps recomputed from Jira's fields |
| GitHub Actions | **live** | deploys of the demo repos, for DORA |
| Confluence Cloud | **live** when secrets are set | publishing approved packs |
| Jenkins, LaunchDarkly | adapters tested against example responses in each API's documented format | deploys and kill-switch failures |

Every page and pack says which sources it used (dashboard, Engineering tab).

## Consequences
- Moving a ticket in Jira changes the next forecast and dashboard: the pipeline is real end to end.
- History before the sandbox existed is fictional, and labelled as such.
