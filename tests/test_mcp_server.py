"""The PMO MCP server over a real stdio connection, and its answers against the model it wraps."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

mcp = pytest.importorskip("mcp")   # optional dependency: the core build stays standard-library only

from mcp import ClientSession  # noqa: E402
from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

from pmo.steering import template_narrative  # noqa: E402
from pmo_mcp import server as srv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def call(name, args=None):
    res = asyncio.run(srv.server.call_tool(name, args or {}))
    return [json.loads(c.text) for c in res.content]


def test_client_connects_over_stdio_and_sees_every_tool():
    async def go():
        params = StdioServerParameters(command=sys.executable, args=["-m", "pmo_mcp.server"], cwd=str(ROOT),
                                       env=dict(os.environ))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = sorted(t.name for t in (await session.list_tools()).tools)
                res = await session.call_tool("forecast_initiative", {"initiative": "I1"})
                return tools, json.loads(res.content[0].text)
    tools, row = asyncio.run(go())
    assert tools == ["capacity", "check_grounding", "customer_impact", "data_quality", "decision_log", "decision_memo", "dora", "forecast_initiative",
                     "portfolio_health", "premortem", "risks_and_signals", "scenarios", "what_if"]
    assert row["initiative"] == "I1" and row["p85"] >= row["p50"]


def test_health_matches_the_steering_facts():
    h = call("portfolio_health")[0]
    assert h["predictability_pct"] == srv._facts()["predictability"]["average_pct"]


def test_slower_team_never_makes_a_forecast_earlier():
    rows = call("what_if", {"team_or_initiative": "T1", "factor": 0.5})
    assert rows and all(r["p85"] >= r["p85_before"] for r in rows)


def test_what_if_rejects_unknown_ids_and_silly_factors():
    with pytest.raises(ToolError):
        asyncio.run(srv.server.call_tool("what_if", {"team_or_initiative": "nope", "factor": 1.0}))
    with pytest.raises(ToolError):
        asyncio.run(srv.server.call_tool("what_if", {"team_or_initiative": "T1", "factor": 50}))


# answers: watch
def test_grounding_check_catches_an_invented_number():
    # The server computes facts offline; docs/steering-pack.md now comes from the weekly live run,
    # so check the narrative the server's own facts produce instead of the committed file.
    ok = call("check_grounding", {"text": template_narrative(srv._facts())})[0]
    bad = call("check_grounding", {"text": "Predictability is 97.3% and everything ships 2031-01-01."})[0]
    assert ok["passed"] and not bad["passed"] and "2031-01-01" in bad["ungrounded_numbers"]


def test_ask_report_lists_tool_calls_answer_and_cost():
    from pmo_mcp.ask_report import report
    log = [
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "mcp__pmo__forecast_initiative", "input": {"initiative": "I3"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": "x"}}]}},
        {"type": "result", "result": "Document intake is at risk.", "num_turns": 4, "total_cost_usd": 0.0712},
    ]
    out = report(log, "What is at risk?")
    assert '1. `forecast_initiative` {"initiative": "I3"}' in out
    assert "Read" not in out.split("### Answer")[0]          # only portfolio tools are listed
    assert "Document intake is at risk." in out and "4 turns, $0.07" in out


def test_ask_report_flags_an_answer_without_tool_calls():
    from pmo_mcp.ask_report import report
    out = report([{"type": "result", "result": "Probably fine.", "num_turns": 1, "total_cost_usd": 0.01}], "q")
    assert "Treat the answer as unsupported" in out


def test_answer_mode_checks_numbers_only_and_why_tools_explain_risk():
    f = srv._facts()
    top = f["forecast"][0]
    answer = f"{top['name']} has a {top['p85']} date at 85% confidence."
    assert srv.check_grounding(answer, full_pack=False)["passed"]
    assert not srv.check_grounding(answer)["passed"]                      # a pack must cover more
    assert not srv.check_grounding("It is 99.9% done.", full_pack=False)["passed"]
    why = srv.risks_and_signals("document intake")
    assert why["raid"] and all(r["initiative"] == "I3" for r in why["raid"])
    assert any("Dependency" in s for w in why["early_warning"] for s in w["signals"])
    assert any("data engineer" in s["name"] for s in srv.scenarios())


def test_premortem_lists_failure_modes_with_evidence_and_a_plan_item():
    pm = srv.premortem("document intake")
    assert pm["initiative"] == "I3" and pm["question"].startswith("It is ")
    cats = {m["category"] for m in pm["from_the_data"]}
    assert {"Schedule", "Dependency", "Known risk"} <= cats
    assert all(m["evidence"] and m["plan_item"] for m in pm["from_the_data"])
    assert "silence" in pm["for_the_room"]                       # the data prepares; people still decide


def test_premortem_figures_pass_the_grounding_check():
    # found live: an answer quoting the pre-mortem's go-live dates and data completeness failed the check,
    # because those figures were not in the facts the check reads
    pm = srv.premortem("billing")
    text = " ".join(m["evidence"] for m in pm["from_the_data"])
    assert srv.check_grounding(text, full_pack=False)["passed"], srv.check_grounding(text, full_pack=False)


ARGS = {"forecast_initiative": {"initiative": "I1"}, "what_if": {"team_or_initiative": "I1", "factor": 0.8},
        "check_grounding": {"text": "Predictability is 61%."}, "risks_and_signals": {"initiative": "I1"},
        "premortem": {"initiative": "I1"}, "decision_memo": {"initiative": "I1"}}


def test_no_tool_takes_a_path_or_hands_back_a_secret(monkeypatch):
    """What the server gives a model is computed facts. No tool reads a file or an address the model names, and a
    token in the environment never comes back in an answer."""
    planted = {"JIRA_API_TOKEN": "tok-do-not-leak-7f3a", "ANTHROPIC_API_KEY": "key-do-not-leak-91bc", "JIRA_EMAIL": "nobody@invalid.example"}
    for name, value in planted.items():
        monkeypatch.setenv(name, value)
    tools = asyncio.run(srv.server.list_tools())
    taken = {name for t in tools for name in (t.input_schema or {}).get("properties", {})}
    assert taken == {"initiative", "team_or_initiative", "factor", "text", "full_pack"}, taken
    said = json.dumps([call(t.name, ARGS.get(t.name)) for t in tools], ensure_ascii=False)
    assert len(said) > 2000   # the tools did answer
    for value in planted.values():
        assert value not in said
