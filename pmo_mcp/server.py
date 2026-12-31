"""MCP server: the PMO's numbers as tools, so an engineering or product lead can ask their own AI client.

    pip install "mcp>=2.3,<3" && python -m pmo_mcp.server      # stdio

Example questions in Claude Code or Claude Desktop, with this server connected:
  "Which initiatives are off track, and what is the 85% confidence date for each?"
  "If the Claims team's throughput drops 20%, does the claims portal still make its target?"
  "Check this steering summary before I send it."  -> check_grounding

Every answer is computed from the same model as the dashboard and the steering pack, so the numbers in
a chat match the numbers in the forum. Tools are read-only.
"""
from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from pmo import decisions, operating, planning, signals
from pmo import metrics as m
from pmo.decision import decision_memo as run_decision_memo
from pmo.forecast import forecast
from pmo.generate import build
from pmo.premortem import premortem as run_premortem
from pmo.steering import check, facts

ROOT = Path(__file__).resolve().parent.parent

server = MCPServer(
    name="pmo",
    instructions=(
        "Portfolio data for a software delivery organisation: forecasts (P50/P85 dates and the chance of "
        "meeting the target), predictability, flow, capacity, data quality, DORA metrics, and a grounding check "
        "for any text that quotes these numbers. Quote numbers exactly as returned."
    ),
)


@lru_cache(maxsize=1)
def _portfolio():
    """Recorded history, overlaid with live Jira state when PMO_SOURCE=jira and Jira is configured,
    so answers match the dashboard and the steering pack built in the same run."""
    p = build()
    if os.getenv("PMO_SOURCE") == "jira":
        from connectors import jira
        if jira.configured():
            jira.pull(p)
    return p


@lru_cache(maxsize=1)
def _facts() -> dict[str, Any]:
    """The facts every tool answers from. With PMO_FACTS set to a file, they are read from that file and nothing is
    pulled or computed again: the weekly job freezes the facts before a model runs and points this at them, so the
    model's self-check reads what the gate will read, and the process the model can reach holds no Jira token."""
    frozen = os.getenv("PMO_FACTS")
    if frozen:
        at = Path(frozen)
        text = (at if at.is_absolute() else Path(__file__).resolve().parent.parent / at).read_text(encoding="utf-8")
        seen = os.getenv("PMO_SEEN")
        if seen:                      # for the owner's eye in the job log: which facts this process read. Not a control.
            try:
                Path(seen).write_text(hashlib.sha256(text.encode("utf-8")).hexdigest()[:12], encoding="utf-8")
            except OSError:
                pass
        return json.loads(text)
    return json.loads(json.dumps(facts(_portfolio()), default=str))


@server.tool(description="Headline health: predictability, flow (cycle time, ageing WIP), quality and each "
                         "initiative's forecast status.")
def portfolio_health() -> dict:
    f = _facts()
    return {"as_of": f["as_of"], "sprint": f["sprint"],
            "predictability_pct": f["predictability"]["average_pct"],
            "flow": {k: f["flow"][k] for k in ("cycle_time_p50", "cycle_time_p85", "wip_items", "wip_older_than_14d")},
            "escape_rate_pct": f["quality"]["escape_rate_pct"],
            "initiatives": [{k: x[k] for k in ("initiative", "name", "status", "p85", "target")} for x in f["forecast"]]}


@server.tool(description="Monte Carlo forecast for one initiative (id like I3 or part of its name), or all: "
                         "P50 and P85 dates and the chance of meeting the target date.")
def forecast_initiative(initiative: str | None = None) -> list[dict]:
    rows = _facts()["forecast"]
    if initiative:
        q = initiative.lower()
        rows = [r for r in rows if r["initiative"].lower() == q or q in r["name"].lower()]
        if not rows:
            raise ToolError(f"no initiative matches '{initiative}'")
    return rows


@server.tool(description="What-if: rerun the forecast with one team's or initiative's throughput scaled "
                         "(factor 0.8 = 20% slower, 1.25 = 25% faster). Returns the forecast for every initiative.")
def what_if(team_or_initiative: str, factor: float) -> list[dict]:
    if not 0.1 <= factor <= 3:
        raise ToolError("factor must be between 0.1 and 3")
    p = _portfolio()
    ids = {t.id for t in p.teams} | {i.id for i in p.initiatives}
    if team_or_initiative not in ids:
        raise ToolError(f"unknown id '{team_or_initiative}'. Teams and initiatives: {', '.join(sorted(ids))}")
    base = {r["initiative"]: r for r in _facts()["forecast"]}
    out = []
    for r in forecast(p, throughput_factor={team_or_initiative: factor}):
        b = base[r["initiative"]]
        out.append({**r, "p85_before": b["p85"], "on_time_probability_pct_before": b["on_time_probability_pct"]})
    return out


@server.tool(description="Share of work items per team with complete source data, and the most common gap. "
                         "Metrics from a team below 85% should not go to leadership yet.")
def data_quality() -> list[dict]:
    return operating.data_quality(_portfolio())


@server.tool(description="DORA four keys (deploy frequency, lead time, change failure rate, time to restore) "
                         "from the last live pull of GitHub Actions.")
def dora() -> dict:
    path = ROOT / "data" / "dora.json"
    if not path.exists():
        raise ToolError("no DORA pull yet; run `PMO_DORA=live python build.py`")
    return json.loads(path.read_text())


@server.tool(description="Grounding check for any text that quotes portfolio numbers: lists numbers or dates "
                         "not found in the data. With full_pack=true (a steering pack) it also requires every "
                         "off-track or at-risk initiative and the top RAID item; use full_pack=false for a short answer.")
def check_grounding(text: str, full_pack: bool = True) -> dict:
    return check(text, _facts(), full_pack=full_pack)


@server.tool(description="Why an initiative is at risk: open RAID items ranked by score (owner, age, description) and "
                         "the early-warning signals per initiative (forecast odds, ageing work, late dependencies).")
def risks_and_signals(initiative: str | None = None) -> dict:
    p = _portfolio()
    raid = m.raid(p)
    warnings = signals.early_warning(p, forecast(p))
    if initiative:
        q = initiative.lower()
        ids = {i.id for i in p.initiatives if q in i.id.lower() or q in i.name.lower()}
        if not ids:
            raise ToolError(f"no initiative matches {initiative!r}")
        raid = [r for r in raid if r["initiative"] in ids]
        warnings = [w for w in warnings if w["initiative"] in ids]
    return {"raid": raid, "early_warning": warnings}


@server.tool(description="Pre-mortem starter for one initiative (id like I3 or part of its name): 'it is the target "
                         "date and this has failed; why?' answered first by the data, with evidence and a suggested "
                         "plan item for each failure mode. The team adds what the data can't see.")
def premortem(initiative: str) -> dict:
    p = _portfolio()
    q = initiative.lower()
    match = next((i for i in p.initiatives if q == i.id.lower() or q in i.name.lower()), None)
    if match is None:
        raise ToolError(f"no initiative matches {initiative!r}")
    return json.loads(json.dumps(run_premortem(p, forecast(p), match.id), default=str))


@server.tool(description="Decision memo for one initiative (id like I5 or part of its name): three costed options "
                         "(re-date to the P85, cut scope to keep the date, defer the team's other initiative), each "
                         "rerun through the forecast with the insurers whose go-live moves, and the recommendation "
                         "chosen by a fixed rule.")
def decision_memo(initiative: str) -> dict:
    p = _portfolio()
    q = initiative.lower()
    match = next((i for i in p.initiatives if q == i.id.lower() or q in i.name.lower()), None)
    if match is None:
        raise ToolError(f"no initiative matches {initiative!r}")
    return json.loads(json.dumps(run_decision_memo(p, match.id), default=str))


@server.tool(description="The forum's decision log: each decision with its question, the option chosen and why, who "
                         "decided, the review date, and its actions with owner, due date and state (open, overdue, "
                         "done). Overdue actions come first.")
def decision_log() -> dict:
    from datetime import date as _date
    return decisions.status(decisions.load(ROOT / "docs/decisions/log.json"), _date.today())


@server.tool(description="The trade-off scenarios prepared for the forum (support cap, deferring an initiative, "
                         "lending a data engineer), each rerun through the same Monte Carlo, with the change in "
                         "each affected initiative's chance of hitting its target.")
def scenarios() -> list[dict]:
    return json.loads(json.dumps(planning.scenarios(_portfolio()), default=str))


@server.tool(description="Customer implementations that wait on a release: for each insurer, the release it needs "
                         "at 85% confidence, the earliest go-live that allows, and whether its planned go-live moves.")
def customer_impact() -> dict:
    return planning.customer_impact(_portfolio(), forecast(_portfolio()))


@server.tool(description="Capacity by team over recent sprints, split by work stream, against the agreed target.")
def capacity() -> dict:
    return m.capacity(_portfolio())


if __name__ == "__main__":
    server.run("stdio")
