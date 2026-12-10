# Changelog

## 6.2.0 — 2026-12-10
- **Decision log** (`docs/decisions/log.json`, `pmo/decisions.py`, Decisions tab, MCP tool, playbook 08): each forum decision with its options, the choice and why, who decided, a review date and actions with owners and due dates. The build checks every entry against its decision memo and flags overdue actions. The Billing decision is the first entry.

## 6.1.0 — 2026-12-10
- **Decision memo** (`pmo/decision.py`, `decide.py`, Decision memo workflow, MCP tool): three costed options for an initiative that will miss its date, each rerun through the forecast with the insurers it moves, and a recommendation chosen by a fixed rule. Gated by the grounding check, opened as a pull request.
- **RAID plan items.** Each entry can carry its plan item and a report-back date, shown on the dashboard. The Billing pre-mortem's top three reasons are logged as R8, R9 and R3.

## 6.0.0 — 2026-12-08
- **Live data.** Jira Cloud connector (current state overlaid on recorded history), Confluence Cloud publisher, GitHub Actions deploys; Jenkins and LaunchDarkly adapters. Standard library only.
- **DORA four keys** (`pmo/dora.py`) and an Engineering tab on the dashboard showing where each number came from.
- **MCP server** (`pmo_mcp/`): forecasts, what-if, data quality, DORA and the grounding check as tools.
- **Weekly steering-pack workflow:** Claude Code drafts in GitHub Actions, grounding gate, pull request for human approval, Confluence on merge.
- Seed workflow for a Jira sandbox.
- ruff, mypy, coverage floor, CODEOWNERS, Dependabot, ADRs.

## 5.0.0 — 2026-12-06
- Operating model, planning and capacity, early warning, release plan, first 120 days.

## 4.0.0 — 2026-12-04
- Agent-drafted packs in `packs/` and the grounding check in CI.

## 1.0.0 – 3.0.0 — 2026-11-26 to 2026-12-03
- Data model, metrics, Monte Carlo forecasts, steering pack, dashboard.
