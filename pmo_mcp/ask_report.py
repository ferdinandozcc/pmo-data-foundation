"""Turns a Claude Code run log (claude-code-action's execution file) into a readable report:
the question, every MCP tool the agent called with its arguments, the answer, turns and cost.

  python -m pmo_mcp.ask_report <execution_file.json> "<question>" >> "$GITHUB_STEP_SUMMARY"
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _messages(raw: str) -> list[dict]:
    raw = raw.strip()
    if raw.startswith("["):
        return json.loads(raw)
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def report(messages: list[dict], question: str) -> str:
    calls, answer, turns, cost = [], "", None, None
    for msg in messages:
        if msg.get("type") == "assistant":
            for block in msg.get("message", {}).get("content", []):
                if block.get("type") == "tool_use" and block.get("name", "").startswith("mcp__pmo__"):
                    args = json.dumps(block.get("input") or {}, ensure_ascii=False)
                    calls.append(f"`{block['name'].removeprefix('mcp__pmo__')}` {args if args != '{}' else ''}".strip())
        elif msg.get("type") == "result":
            answer = msg.get("result") or ""
            turns, cost = msg.get("num_turns"), msg.get("total_cost_usd")
    lines = ["## Ask the portfolio", "", f"**Question:** {question}", "", "### Tools the agent called"]
    lines += [f"{n}. {c}" for n, c in enumerate(calls, 1)] or ["None. Treat the answer as unsupported."]
    lines += ["", "### Answer", "", answer or "_No answer returned._", ""]
    if turns is not None:
        lines.append(f"_{turns} turns, ${cost:.2f} in model usage. Numbers come only from the tools above, "
                     "computed from live Jira and the recorded history._")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(report(_messages(Path(sys.argv[1]).read_text()), sys.argv[2]))
