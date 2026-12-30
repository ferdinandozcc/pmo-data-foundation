"""CLAUDE.md's rules point at code, and the guard refuses what they forbid without stopping the weekly draft."""
import ast
import importlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_every_house_rule_points_at_code_that_exists():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert len([ln for ln in text.splitlines() if ln.startswith("- ")]) >= 5
    refs = [r for r in re.findall(r"`([^`\s]+)`", text) if "/" in r and "<" not in r and not r.endswith("/")]
    assert len(refs) >= 12
    for ref in refs:
        path, _, symbol = ref.partition("::")
        assert (ROOT / path).exists(), ref
        if symbol and path.startswith("tests/"):
            assert f"def {symbol}(" in (ROOT / path).read_text(encoding="utf-8"), ref
        elif symbol:
            mod = importlib.import_module(path.removesuffix(".py").replace("/", "."))
            assert hasattr(mod, symbol), ref


def test_done_means_what_ci_runs():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    for cmd in ("ruff check .", "mypy", "pytest", "python check_packs.py"):
        assert cmd in ci, cmd


def test_the_core_imports_only_the_standard_library():
    """Module-level imports only: an optional dependency is imported inside the function that needs it."""
    local = {"pmo", "connectors", "operate", "pmo_mcp"}
    for folder in ("pmo", "connectors"):
        for f in sorted((ROOT / folder).glob("*.py")):
            for node in ast.parse(f.read_text(encoding="utf-8")).body:
                names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                         else [node.module or ""] if isinstance(node, ast.ImportFrom) and node.level == 0 else [])
                for name in names:
                    top = name.split(".")[0]
                    assert top in sys.stdlib_module_names or top in local, f"{f.name} imports {name}"


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _keys(v)


# answers: touch
def test_no_data_file_names_a_person_field():
    """Nothing in the data identifies or measures one person. `points_per_person_sprint` is a team's planning
    average (capacity = people x that), set per team and never recorded per individual."""
    person = ("assignee", "individual", "per_engineer", "engineer_name", "person_name", "reporter", "email")
    for f in sorted((ROOT / "data").glob("*.json")):
        for key in _keys(json.loads(f.read_text(encoding="utf-8"))):
            assert not any(word in key.lower() for word in person), f"{f.name}: {key}"


def _guard(call: dict) -> int:
    spec = importlib.util.spec_from_file_location("guard", ROOT / "tools" / "guard.py")
    assert spec and spec.loader
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    return 2 if guard.check(call) else 0


# answers: touch
def test_the_coding_agent_cannot_approve_publish_or_rewrite_the_evidence():
    refused = [
        {"tool_name": "Bash", "tool_input": {"command": "gh pr merge 51 --squash"}},
        {"tool_name": "Bash", "tool_input": {"command": "gh pr review 51 --approve"}},
        {"tool_name": "Bash", "tool_input": {"command": "tools/ledger_record.sh steering-pack success schedule 06:17"}},
        {"tool_name": "Bash", "tool_input": {"command": "gh workflow run steering-pack.yml"}},
        {"tool_name": "Bash", "tool_input": {"command": "gh variable set PMO_CLIENT --body example"}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "data" / "facts.json")}},
        {"tool_name": "Write", "tool_input": {"file_path": str(ROOT / "packs" / "2026-12-14.facts.json")}},
        {"tool_name": "Edit", "tool_input": {"file_path": "docs/decisions/log.json"}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "clients" / "example.toml")}},
        {"tool_name": "Bash", "tool_input": {"command": "sed -i 's/0.5/0.9/' data/facts.json"}},
        {"tool_name": "Write", "tool_input": {"file_path": str(ROOT / "CLAUDE.md")}},
        {"tool_name": "Bash", "tool_input": {"command": "python build.py"}},                 # it would replace the live data with the recorded set
        {"tool_name": "Bash", "tool_input": {"command": "PMO_SOURCE=jira python3 build.py > /dev/null"}},
        {"tool_name": "Bash", "tool_input": {"command": "ruff check . && python ./build.py"}},
        {"tool_name": "Edit", "tool_input": {"file_path": "docs/index.html"}},                 # the page is rendered, never typed
        {"tool_name": "Write", "tool_input": {"file_path": str(ROOT / "docs" / "steering-pack.md")}},
        {"tool_name": "Bash", "tool_input": {"command": "sed -i 's/0%/90%/' docs/index.html"}},
    ]
    assert [_guard(c) for c in refused] == [2] * len(refused)


def test_the_weekly_draft_and_ordinary_work_are_not_stopped():
    allowed = [
        {"tool_name": "Write", "tool_input": {"file_path": str(ROOT / "packs" / "2026-12-21.md")}},
        {"tool_name": "Write", "tool_input": {"file_path": "packs/2026-12-21.md"}},
        {"tool_name": "Read", "tool_input": {"file_path": str(ROOT / "data" / "facts.json")}},
        {"tool_name": "Bash", "tool_input": {"command": "python render.py"}},
        {"tool_name": "Bash", "tool_input": {"command": "python render.py --check"}},
        {"tool_name": "Bash", "tool_input": {"command": "rm -rf /tmp/b && cp -r . /tmp/b && cd /tmp/b && python build.py"}},
        {"tool_name": "Bash", "tool_input": {"command": "grep -n sources build.py"}},
        {"tool_name": "Bash", "tool_input": {"command": "python check_packs.py packs/2026-12-21.md"}},
        {"tool_name": "Bash", "tool_input": {"command": "cat data/facts.json"}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "pmo" / "forecast.py")}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "docs" / "metrics-framework.md")}},
    ]
    assert [_guard(c) for c in allowed] == [0] * len(allowed)


# answers: watch
def test_the_guard_is_wired_before_every_shell_command_and_edit():
    s = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    assert any("Bash" in h["matcher"] and "Write" in h["matcher"]
               and any("tools/guard.py" in c["command"] for c in h["hooks"]) for h in s["hooks"]["PreToolUse"])


# answers: stop
def test_one_flag_pauses_every_job_the_agent_runs_in():
    """PMO_PAUSED has to stop every job of every workflow that can run the agent, not only the scheduled ones:
    the heartbeat restarts the early warning through a manual start, so a pause that let manual starts through
    would be undone by the next heartbeat."""
    import re
    from pathlib import Path
    flows = Path(__file__).resolve().parent.parent / ".github" / "workflows"
    for name in ("steering-pack", "early-warning", "heartbeat", "decision-memo", "ask-the-portfolio"):
        text = (flows / f"{name}.yml").read_text()
        jobs = text[text.index("\njobs:"):]
        names = re.findall(r"^  ([a-z_-]+):\n((?:    .*\n|\n)*)", jobs, re.M)
        assert [n for n, _ in names][0] == "paused", name
        for job, body in names:
            first = next(line.strip() for line in body.splitlines() if line.strip() and not line.strip().startswith("#"))
            want = "if: vars.PMO_PAUSED == 'true'" if job == "paused" else "if: vars.PMO_PAUSED != 'true'"
            assert first.startswith(want), (name, job, first)
            # One condition per job: a second "if:" makes the file invalid and GitHub then runs nothing from it.
            assert len(re.findall(r"^    if:", body, re.M)) == 1, (name, job)



def test_the_three_question_strip_is_what_the_tagged_tests_say():
    """Nobody writes the strip by hand. A test says which question it answers with a comment on the line above it, and
    the published file has to match. A question with no test stays on the strip, empty, and the image says so."""
    import json
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    tagged = {key: [] for key in ("touch", "watch", "stop")}
    for path in sorted((root / "tests").glob("test_*.py")):
        for key, name in re.findall(r"^# answers: (\w+)\n(?:@.*\n)*def (test_\w+)\(", path.read_text(encoding="utf-8"), re.M):
            tagged[key].append({"file": f"tests/{path.name}", "test": name})
    strip = json.loads((root / "docs/readme" / "strip.json").read_text(encoding="utf-8"))
    assert [q["key"] for q in strip["questions"]] == ["touch", "watch", "stop"]
    assert {q["key"]: q["tests"] for q in strip["questions"]} == tagged
    image = (root / "docs/readme" / "strip-light.svg").read_text(encoding="utf-8")
    for q in strip["questions"]:
        if not q["tests"]:
            assert "not covered yet" in image


def test_the_agent_is_offered_the_render_and_not_the_build():
    allow = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["allow"]
    assert any("render.py" in a for a in allow) and not any("build.py" in a for a in allow)
    done = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "python render.py --check" in done[done.index("Done means"):]
