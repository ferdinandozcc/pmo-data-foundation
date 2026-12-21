# Changelog

## 6.5.0 — 2026-12-21
- **Look-back** (`pmo/lookback.py`): each pack's pull request now says how its forecast compares with the last pack's and, once an initiative has finished its committed work, how many earlier forecasts held their 85% date. Its first finding: every pack since 8 December carries the same forecast, because the demo board does not move, so no hit rate is shown yet.
- **One pause flag** (`PMO_PAUSED`): a repository variable that stops every job the agent runs in, whatever started it, with a drill in `docs/production/README.md` and a test that no job is left out.
- **The twelve pieces of a persistent agent** (`docs/persistent-agent.md`): what this repository has of each, by file, and what is missing.

## 6.4.0 — 2026-12-20
- **Running it for a real team** (`operate/`, `clients/`, `docs/production/`): one client file with the success and stop criteria agreed before the first run, refused if it holds a secret or a per-person field. Every early-warning run is recorded on an `ops-ledger` branch with its scheduler delay, and a heartbeat checks it succeeded before the working day starts, opening one issue and restarting it if not. The early warning can now be started by an external scheduler. Onboarding checklist and runbook.

## 6.3.1 — 2026-12-15
- **D1.4 closed.** Nordhavn Mutual and Vistula Life were told the plan and their go-live dates were confirmed, on the due date. D1 has one open action left, D1.5, due 2026-12-18.

## 6.3.0 — 2026-12-10
- **Insurer notes** (`pmo/customer_notes.py`, `notes.py`, playbook 09): one note per insurer whose go-live depended on a decision, drafted from the decision log and its memo, checked in CI, approved by the account owner in a pull request. A margin under two weeks is flagged to the account owner and logged as a risk. Notes for Nordhavn Mutual and Vistula Life, and R10 for Vistula's thin margin.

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
