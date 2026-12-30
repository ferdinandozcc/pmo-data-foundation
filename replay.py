"""What the grounding check catches and what it does not, measured on every saved steering pack.

Each saved pack is put through `pmo.steering.check` as it was merged, and again after one small fault is made in it by
code. The verdicts are kept in `packs/replay.json`. A change to the check that moves a verdict has to commit the new
file, so the before and after can be read in the pull request. The README table is written from the same verdicts.

    python replay.py            # write packs/replay.json and the table in the README
    python replay.py --check    # exit 1 if either is not what the check says today
"""
from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

from pmo.steering import check

ROOT = Path(__file__).resolve().parent
PACKS, REPLAY, README = ROOT / "packs", ROOT / "packs" / "replay.json", ROOT / "README.md"
START, END = "<!-- boundary:start -->", "<!-- boundary:end -->"
PCT = re.compile(r"\d+(?:\.\d+)?%")
Fault = Callable[[str, dict], "str | None"]


def _line_of(text: str, row: dict) -> str | None:
    """The first line that names an initiative together with its own odds."""
    odds = f"{row['on_time_probability_pct']}%"
    return next((ln for ln in text.splitlines() if row["name"] in ln and odds in ln), None)


def swapped(text: str, f: dict) -> str | None:
    seen = list(dict.fromkeys(PCT.findall(text)))
    if len(seen) < 2:
        return None
    a, b = seen[:2]
    return text.replace(a, "\0").replace(b, a).replace("\0", b)


def other_initiative(text: str, f: dict) -> str | None:
    for row in f["forecast"]:
        line = _line_of(text, row)
        other = next((r for r in f["forecast"] if r["on_time_probability_pct"] != row["on_time_probability_pct"]), None)
        if line and other:
            new = line.replace(f"{row['on_time_probability_pct']}%", f"{other['on_time_probability_pct']}%", 1)
            return text.replace(line, new, 1)
    return None


def other_date(text: str, f: dict) -> str | None:
    for row in f["forecast"]:
        line = next((ln for ln in text.splitlines() if row["name"] in ln and row["target"] in ln), None)
        other = next((r["target"] for r in f["forecast"] if r["target"] not in (row["target"], row["p50"], row["p85"])), None)
        if line and other:
            return text.replace(line, line.replace(row["target"], other, 1), 1)
    return None


def other_unit(text: str, f: dict) -> str | None:
    first = PCT.search(text)
    return text.replace(first.group(), first.group()[:-1] + " days", 1) if first else None


def always_allowed(text: str, f: dict) -> str | None:
    return text + "\nThe backlog holds 180 open defects.\n"


def real_number_of_nothing(text: str, f: dict) -> str | None:
    return text + f"\nSupport tickets fell by {f['forecast'][0]['remaining_items']} this week.\n"


def unknown_id(text: str, f: dict) -> str | None:
    return text + "\nDecision D99 is closed and risk R99 is retired.\n"


def month_only(text: str, f: dict) -> str | None:
    return text + "\nThe go-live moves to 2031-07.\n"


def invented(text: str, f: dict) -> str | None:
    return text + "\nConfidence in the plan is 97.31%.\n"


# The name is what a reader sees. Every fault here is made by code written by the author of the check.
FAULTS: dict[str, Fault] = {
    "Two real percentages swapped": swapped,
    "An initiative given another initiative's odds": other_initiative,
    "An initiative given another initiative's target date": other_date,
    "A percentage turned into days": other_unit,
    "An invented figure that equals a number the check always allows": always_allowed,
    "A real number said of something the facts do not hold": real_number_of_nothing,
    "A decision and a risk that are in no fact": unknown_id,
    "A month with no day, in no fact": month_only,
    "An invented percentage": invented,
}
WRITTEN_BY = "code in replay.py, by the author of the check"


def saved() -> list[Path]:
    return [p for p in sorted(PACKS.glob("*.md")) if p.name not in ("README.md", "AGENT_PROMPT.md")]


def verdicts(only: set[str] | None = None) -> dict:
    """Verdicts on every saved pack, or on the named ones. The weekly job adds a pack without running this, so a
    pack that is not in the kept file yet is no fault. It is taken in the next time `python replay.py` is run."""
    out: dict = {"written_by": WRITTEN_BY, "packs": {}}
    for pack in saved():
        if only is not None and pack.name not in only:
            continue
        text, facts = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
        row = {"as_saved": "passed" if check(text, facts)["passed"] else "refused", "faults": {}}
        for name, make in FAULTS.items():
            broken = make(text, facts)
            if broken is None or broken == text:
                row["faults"][name] = "could not be made"
            else:
                row["faults"][name] = "passed" if check(broken, facts)["passed"] else "refused"
        out["packs"][pack.name] = row
    return out


def table(v: dict) -> str:
    packs = v["packs"]
    lines = [START,
             f"Measured on {len(packs)} saved packs, the newest {max(packs)[:10]}, by `python replay.py`. Do not edit by hand.", "",
             "| A fault made in a saved pack | Packs it could be made in | Refused by the check | Let through |", "|---|---|---|---|"]
    through = made = 0
    for name in FAULTS:
        got = [row["faults"][name] for row in packs.values()]
        n, refused, passed = sum(g != "could not be made" for g in got), got.count("refused"), got.count("passed")
        through, made = through + passed, made + n
        lines.append(f"| {name} | {n} | {refused} | {passed} |")
    ok = sum(row["as_saved"] == "passed" for row in packs.values())
    lines += ["", (f"{ok} of the {len(packs)} packs pass as they were saved. Of the {made} faulty copies, the check let {through} through. "
                   f"Every fault was made by {WRITTEN_BY.split(', ')[0]}, written by the person who wrote the check, "
                   "so the count of what gets through is a floor."), END]
    return "\n".join(lines)


def readme_with(block: str) -> str:
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit(f"README.md has lost its {START} and {END} lines.")
    return text[:text.index(START)] + block + text[text.index(END) + len(END):]


def main(argv: list[str]) -> int:
    old = json.loads(REPLAY.read_text(encoding="utf-8")) if REPLAY.is_file() else {"packs": {}}
    v = verdicts(set(old["packs"]) if "--check" in argv else None)
    kept, readme = json.dumps(v, indent=1, ensure_ascii=False) + "\n", readme_with(table(v))
    if "--check" in argv:
        gone = [f"{pack}: is in packs/replay.json and is no longer a saved pack" for pack in old["packs"] if pack not in v["packs"]]
        moved = gone + [f"{pack}: {name}: was {was}, is {row['faults'][name]}" for pack, row in v["packs"].items()
                 for name, was in old["packs"].get(pack, {}).get("faults", {}).items() if row["faults"].get(name) != was]
        stale = [] if REPLAY.is_file() and REPLAY.read_text(encoding="utf-8") == kept else ["packs/replay.json is not what the check says today"]
        stale += [] if README.read_text(encoding="utf-8") == readme else ["the table in README.md is not what the check says today"]
        for line in moved + stale:
            print(line, file=sys.stderr)
        if moved or stale:
            print("Run `python replay.py` and commit the result, so the change in verdicts can be read.", file=sys.stderr)
            return 1
        new = [p.name for p in saved() if p.name not in old["packs"]]
        print(f"{len(v['packs'])} saved packs and {len(FAULTS)} faults: the kept verdicts are what the check says today."
              + (f" Not replayed yet: {', '.join(new)}." if new else ""))
        return 0
    REPLAY.write_text(kept, encoding="utf-8")
    README.write_text(readme, encoding="utf-8")
    print(f"Wrote packs/replay.json and the table in README.md for {len(v['packs'])} saved packs.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
