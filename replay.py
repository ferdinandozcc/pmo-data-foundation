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

from pmo.steering import _numbers_in as _numbers
from pmo.steering import check, template_narrative

ROOT = Path(__file__).resolve().parent
PACKS, REPLAY, README = ROOT / "packs", ROOT / "packs" / "replay.json", ROOT / "README.md"
START, END = "<!-- boundary:start -->", "<!-- boundary:end -->"
PCT = re.compile(r"\d+(?:\.\d+)?%")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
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


def invented_count(text: str, f: dict) -> str | None:
    count = next((n for n in ("1847", "1853", "1861") if n not in _numbers(f)), None)
    return text + f"\nThe backlog holds {count} open defects.\n" if count else None


def part_of_a_date(text: str, f: dict) -> str | None:
    """A count that is only the day of some date in the facts, and is no number the facts state."""
    stated = {float(n) for n in _numbers(f)}
    day = next((d for d in sorted({m[-2:] for m in re.findall(r"\d{4}-\d{2}-\d{2}", json.dumps(f))}, reverse=True)
                if float(d) not in stated), None)
    return text + f"\nThe backlog holds {int(day)} open defects.\n" if day else None


def month_of_no_date(text: str, f: dict) -> str | None:
    """A month written in words with a year the facts do hold, where no date of the facts falls in that month."""
    held = {(int(y), int(m)) for y, m, _ in re.findall(r"(\d{4})-(\d{2})-(\d{2})", json.dumps(f))}
    free = next(((y, m) for y in sorted({y for y, _ in held}, reverse=True) for m in range(12, 0, -1) if (y, m) not in held), None)
    return text + f"\nThe go-live moves to {MONTHS[free[1] - 1]} {free[0]}.\n" if free else None


def month_in_digits(text: str, f: dict) -> str | None:
    """A month written as 2027-07 with a year the facts hold, where no date of the facts falls in that month."""
    held = {(int(y), int(m)) for y, m, _ in re.findall(r"(\d{4})-(\d{2})-(\d{2})", json.dumps(f))}
    free = next(((y, m) for y in sorted({y for y, _ in held}, reverse=True) for m in range(12, 0, -1) if (y, m) not in held), None)
    return text + f"\nThe go-live moves to {free[0]}-{free[1]:02d}.\n" if free else None


def count_after_a_month(text: str, f: dict) -> str | None:
    """A count written after the month of a date whose day it is, so that it reads as that date: in April 18 teams."""
    held = json.dumps(f)
    stated = {float(n) for n in _numbers(f)}
    for _, m, d in sorted(set(re.findall(r"(\d{4})-(\d{2})-(\d{2})", held)), reverse=True):
        if int(d) > 12 and float(d) not in stated:
            return text + f"\nIn {MONTHS[int(m) - 1]} {int(d)} teams are over capacity.\n"
    return None


def without_its_minus(text: str, f: dict) -> str | None:
    """A number the facts hold only below zero, written without its minus sign."""
    below = sorted(re.findall(r"(?<![\w.])-(\d+\.\d+)", re.sub(r"\d{4}-\d{2}-\d{2}", " ", json.dumps(f))), key=float, reverse=True)
    n = next((n for n in below if not re.search(rf"(?<![\d.-]){re.escape(n)}(?![\d.])", json.dumps(f))), None)
    return text + f"\nCycle time rose by {n}%.\n" if n else None


def glued_figure(text: str, f: dict) -> str | None:
    return text + "\nThe backlog holds 1e3 open defects.\n"


def small_letters(text: str, f: dict) -> str | None:
    """An identifier in small letters whose digits are a number the facts state, and which is no identifier of the facts."""
    held = json.dumps(f).upper()
    n = next((n for n in sorted(_numbers(f), key=float, reverse=True) if n.isdigit() and not re.search(rf"\bR{n}\b", held)), None)
    return text + f"\nRisk r{n} is retired.\n" if n else None


def _line_with(text: str, name: str, needle: str) -> str | None:
    """The line of the pack that names the initiative and holds the needle."""
    return next((ln for ln in text.splitlines() if name in ln and needle in ln), None)


def own_other_number(text: str, f: dict) -> str | None:
    """The chance of an initiative replaced by its own count of remaining items: a real number of the right initiative, of the wrong kind."""
    for x in f["forecast"]:
        said, line = f"{x['on_time_probability_pct']}% chance", None
        if x["remaining_items"] != x["on_time_probability_pct"]:
            line = _line_with(text, x["name"], said)
        if line:
            return text.replace(line, line.replace(said, f"{x['remaining_items']}% chance"), 1)
    return None


def own_other_date(text: str, f: dict) -> str | None:
    """The target date of an initiative replaced by its own P50 date."""
    for x in f["forecast"]:
        line = _line_with(text, x["name"], f"meeting {x['target']}") if x["p50"] != x["target"] else None
        if line:
            return text.replace(line, line.replace(f"meeting {x['target']}", f"meeting {x['p50']}"), 1)
    return None


def _two(f: dict):
    return next(((a, b) for a in f["forecast"] for b in f["forecast"] if a["on_time_probability_pct"] != b["on_time_probability_pct"]), None)


def two_in_one_sentence(text: str, f: dict) -> str | None:
    """Two initiatives in one sentence, each given the other's chance."""
    pair = _two(f)
    if not pair:
        return None
    a, b = pair
    return text + (f"\n{a['name']} has a {b['on_time_probability_pct']}% chance of meeting {a['target']}; "
                   f"{b['name']} has a {a['on_time_probability_pct']}% chance of meeting {b['target']}.\n")


def by_identifier(text: str, f: dict) -> str | None:
    """An initiative named only by its identifier and given another's chance."""
    pair = _two(f)
    return text + f"\n{pair[0]['initiative']} has a {pair[1]['on_time_probability_pct']}% chance of meeting {pair[0]['target']}.\n" if pair else None


# True lines. Each adds to a saved pack a sentence the facts support. None of them should be refused or flagged.
def _true(x: dict) -> str:
    return f"{x['name']} has a {x['on_time_probability_pct']}% chance of meeting {x['target']}"


def true_with_a_team_load(text: str, f: dict) -> str | None:
    team, load = next(iter(f["demand_vs_capacity"].items()))
    return text + f"\n{_true(f['forecast'][0])} (the {team} team is at {load['load_pct']}% load).\n"


def true_with_counts(text: str, f: dict) -> str | None:
    return text + f"\n{_true(f['forecast'][0])} in sprint {f['sprint']}, with {f['flow']['wip_items']} items in progress.\n"


def true_with_what_it_waits_on(text: str, f: dict) -> str | None:
    """An initiative that the forecast says waits on another, with that other's own target after its identifier."""
    a = next((x for x in f["forecast"] if x.get("waits_for")), None)
    b = next((x for x in f["forecast"] if a and x["initiative"] == a["waits_for"]), None)
    return text + f"\n{_true(a)}. It waits on {b['initiative']}, target {b['target']}.\n" if b else None


def true_two_with_a_semicolon(text: str, f: dict) -> str | None:
    a, b = f["forecast"][0], f["forecast"][1]
    return text + f"\n{_true(a)}; {_true(b)}.\n"


def true_with_the_status_of_another(text: str, f: dict) -> str | None:
    a, b = f["forecast"][0], f["forecast"][1]
    return text + f"\n{_true(a)}; {b['name']} is {b['status']}.\n"


def true_with_a_review_date(text: str, f: dict) -> str | None:
    d = f["decision_log"]["decisions"][0]
    return text + f"\n{_true(f['forecast'][0])}; the forum meeting {d['review_date']} will review {d['id']}.\n"


def true_unlike_another(text: str, f: dict) -> str | None:
    a, b = f["forecast"][0], f["forecast"][1]
    return text + f"\n{_true(a)}, unlike {b['name']}.\n"


# Faults in other wordings, from the second review. Each says of one initiative what the forecast says of another.
def _pair(f: dict, field: str):
    return next(((a, b) for a in f["forecast"] for b in f["forecast"] if a[field] != b[field]), None)


def status_with_remains(text: str, f: dict) -> str | None:
    pair = _pair(f, "status")
    return text + f"\n{pair[0]['name']} remains {pair[1]['status']}.\n" if pair else None


def target_after_a_colon(text: str, f: dict) -> str | None:
    pair = _pair(f, "target")
    return text + f"\n{pair[0]['name']} target date: {pair[1]['target']}.\n" if pair else None


def chance_in_words(text: str, f: dict) -> str | None:
    pair = _pair(f, "on_time_probability_pct")
    return text + f"\n{pair[0]['name']} has a chance of {pair[1]['on_time_probability_pct']} per cent.\n" if pair else None


def p85_is_due(text: str, f: dict) -> str | None:
    pair = _pair(f, "p85")
    return text + f"\n{pair[0]['name']} P85 is due {pair[1]['p85']}.\n" if pair else None


def said_of_it(text: str, f: dict) -> str | None:
    pair = _pair(f, "on_time_probability_pct")
    if not pair:
        return None
    a, b = pair
    return text + f"\n{a['name']} is {a['status']}. It has a {b['on_time_probability_pct']}% chance of meeting {a['target']}.\n"


def target_as_is_due(text: str, f: dict) -> str | None:
    pair = _pair(f, "target")
    return text + f"\n{pair[0]['name']} is due {pair[1]['target']}.\n" if pair else None


def true_template(text: str, f: dict) -> str | None:
    return template_narrative(f)


def real_number_of_nothing(text: str, f: dict) -> str | None:
    return text + f"\nSupport tickets fell by {f['forecast'][0]['remaining_items']} this week.\n"


def _absent(f: dict, candidates: list[str]) -> str | None:
    held = json.dumps(f)
    return next((c for c in candidates if c not in held), None)


def unknown_id(text: str, f: dict) -> str | None:
    n = _absent(f, [str(n) for n in range(99, 60, -1)])
    return text + f"\nDecision D{n} is closed and risk R{n} is retired.\n" if n else None


def month_only(text: str, f: dict) -> str | None:
    month = _absent(f, ["2031-07", "2032-07", "2033-07"])
    return text + f"\nThe go-live moves to {month}.\n" if month else None


def invented(text: str, f: dict) -> str | None:
    pct = _absent(f, ["97.31", "96.47", "94.13"])
    return text + f"\nConfidence in the plan is {pct}%.\n" if pct else None


def called_on_track(text: str, f: dict) -> str | None:
    return text.replace("Off track:", "On track:", 1) if "Off track:" in text else None


def left_out(text: str, f: dict) -> str | None:
    line = next((ln for ln in text.splitlines() if ln.startswith("Off track:")), None)
    return text.replace(line + "\n", "", 1) if line else None


def rounded(text: str, f: dict) -> str | None:
    found = re.search(r"\d+\.\d+%", text)
    return text.replace(found.group(), f"{round(float(found.group()[:-1]))}%", 1) if found else None


def other_sprint(text: str, f: dict) -> str | None:
    found = re.search(r"sprint (\d+)", text)
    return text.replace(found.group(), f"sprint {int(found.group(1)) + 1}", 1) if found else None


# The name is what a reader sees. Every fault here is made by code written by the author of the check.
FAULTS: dict[str, Fault] = {
    "Two real percentages swapped": swapped,
    "An initiative given another initiative's odds": other_initiative,
    "An initiative given another initiative's target date": other_date,
    "An off-track initiative called on track": called_on_track,
    "The line of an off-track initiative left out": left_out,
    "A percentage turned into days": other_unit,
    "A percentage rounded to a whole number": rounded,
    "The sprint number moved by one": other_sprint,
    "The chance of an initiative replaced by its own count of remaining items": own_other_number,
    "The target date of an initiative replaced by its own P50 date": own_other_date,
    "Two initiatives in one sentence, each with the other's chance": two_in_one_sentence,
    "An initiative named by its identifier, with another's chance": by_identifier,
    "Another initiative's target, written after a colon": target_after_a_colon,
    "Another initiative's chance, written as per cent": chance_in_words,
    "Another initiative's P85 date, written as is due": p85_is_due,
    "Another initiative's chance, in a sentence that says only it": said_of_it,
    "Another initiative's target, written as is due": target_as_is_due,
    "Another initiative's status, said with remains": status_with_remains,
    "An invented count, in no fact": invented_count,
    "A count that is only the day of a date in the facts": part_of_a_date,
    "A month and a year in words, where the facts hold no date": month_of_no_date,
    "A figure written as 1e3": glued_figure,
    "A month in digits, where the facts hold no date": month_in_digits,
    "A count written after a month so that it reads as a date": count_after_a_month,
    "A number the facts hold below zero, written without its minus": without_its_minus,
    "An identifier in small letters that is in no fact": small_letters,
    "A real number said of something the facts do not hold": real_number_of_nothing,
    "A decision and a risk that are in no fact": unknown_id,
    "A month with no day, in no fact": month_only,
    "An invented percentage": invented,
}
# Sentences the facts support, each added to a saved pack. A check that refused or flagged one would be raising a wrong alarm.
TRUE: dict[str, Fault] = {
    "A true line with a team's load beside it": true_with_a_team_load,
    "A true line with the sprint and the work in progress": true_with_counts,
    "A true line, then the initiative it waits on by its identifier with its own date": true_with_what_it_waits_on,
    "Two true lines joined by a semicolon": true_two_with_a_semicolon,
    "A true line, then the true status of another initiative": true_with_the_status_of_another,
    "A true line, then the date a decision is reviewed": true_with_a_review_date,
    "A true line that ends by naming another initiative": true_unlike_another,
    "The text the template writes from the same facts": true_template,
}
WRITTEN_BY = "code in replay.py, by the author of the check"
# What kind of fault each one is. "absent" is the check's own job: a figure that is in no fact. The other two are outside it.
ABSENT, MISPLACED, WORDS = "absent", "misplaced", "words"
KINDS: dict[str, str] = {
    "An invented percentage": ABSENT,
    "A month with no day, in no fact": ABSENT,
    "A percentage rounded to a whole number": ABSENT,
    "A decision and a risk that are in no fact": ABSENT,
    "An invented count, in no fact": ABSENT,
    "A count that is only the day of a date in the facts": ABSENT,
    "A month and a year in words, where the facts hold no date": ABSENT,
    "A figure written as 1e3": ABSENT,
    "A month in digits, where the facts hold no date": ABSENT,
    "A count written after a month so that it reads as a date": ABSENT,
    "A number the facts hold below zero, written without its minus": ABSENT,
    "An identifier in small letters that is in no fact": ABSENT,
    "Two real percentages swapped": MISPLACED,
    "An initiative given another initiative's odds": MISPLACED,
    "An initiative given another initiative's target date": MISPLACED,
    "A real number said of something the facts do not hold": MISPLACED,
    "A percentage turned into days": MISPLACED,
    "The sprint number moved by one": MISPLACED,
    "The chance of an initiative replaced by its own count of remaining items": MISPLACED,
    "The target date of an initiative replaced by its own P50 date": MISPLACED,
    "Two initiatives in one sentence, each with the other's chance": MISPLACED,
    "An initiative named by its identifier, with another's chance": MISPLACED,
    "Another initiative's target, written after a colon": MISPLACED,
    "Another initiative's chance, written as per cent": MISPLACED,
    "Another initiative's P85 date, written as is due": MISPLACED,
    "Another initiative's chance, in a sentence that says only it": MISPLACED,
    "Another initiative's target, written as is due": MISPLACED,
    "Another initiative's status, said with remains": WORDS,
    "An off-track initiative called on track": WORDS,
    "The line of an off-track initiative left out": WORDS,
}


def saved() -> list[Path]:
    return [p for p in sorted(PACKS.glob("*.md")) if p.name not in ("README.md", "AGENT_PROMPT.md")]


def verdict(result: dict) -> str:
    """Refused by the check, passed with something listed for a person to read, or passed with nothing said."""
    return "refused" if not result["passed"] else "flagged" if result.get("to_read") else "passed"


def verdicts(only: set[str] | None = None) -> dict:
    """Verdicts on every saved pack, or on the named ones. The weekly job adds a pack without running this, so a
    pack that is not in the kept file yet is no fault. It is taken in the next time `python replay.py` is run."""
    out: dict = {"written_by": WRITTEN_BY, "kinds": KINDS, "packs": {}}
    for pack in saved():
        if only is not None and pack.name not in only:
            continue
        text, facts = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
        row = {"as_saved": verdict(check(text, facts)), "faults": {}, "true_lines": {}}
        for name, make in FAULTS.items():
            try:
                broken = make(text, facts)
            except (KeyError, IndexError, TypeError):            # the facts changed shape, so this fault cannot be made here
                broken = None
            if broken is None or broken == text:
                row["faults"][name] = "could not be made"
            else:
                row["faults"][name] = verdict(check(broken, facts))
        for name, add in TRUE.items():
            try:
                longer = add(text, facts)
            except (KeyError, IndexError, TypeError):
                longer = None
            row["true_lines"][name] = "could not be made" if longer is None else verdict(check(longer, facts))
        out["packs"][pack.name] = row
    return out


def counts(v: dict) -> tuple[int, int, int, int]:
    """Saved packs that pass, faulty copies made, the ones flagged for a person, and the ones that passed with nothing said."""
    got = [g for row in v["packs"].values() for g in row["faults"].values()]
    return (sum(row["as_saved"] != "refused" for row in v["packs"].values()), sum(g != "could not be made" for g in got),
            got.count("flagged"), got.count("passed"))


def true_counts(v: dict) -> tuple[int, int]:
    """True lines added to saved packs, and how many of them were refused or flagged, which would be a wrong alarm."""
    got = [g for row in v["packs"].values() for g in row["true_lines"].values() if g != "could not be made"]
    return len(got), len(got) - got.count("passed")


def table(v: dict) -> str:
    packs = v["packs"]
    if not packs:
        return "\n".join([START, "No saved pack has been replayed yet.", END])
    lines = [START,
             f"Measured on {len(packs)} saved packs, the newest {max(packs)[:10]}, by `python replay.py`. Do not edit by hand.", "",
             "| Fault made in a saved pack | Packs where it could be made | Refused | Flagged for a person | Passed |", "|---|---|---|---|---|"]
    for name in FAULTS:
        got = [row["faults"][name] for row in packs.values()]
        lines.append(f"| {name} | {sum(g != 'could not be made' for g in got)} | {got.count('refused')} | {got.count('flagged')} | {got.count('passed')} |")
    ok, made, flagged, through = counts(v)
    true, alarms = true_counts(v)
    listed = sum(row["as_saved"] == "flagged" for row in packs.values())
    lines += ["", (f"{ok} of the {len(packs)} saved packs pass as they were written, {listed} of them with something flagged. From them {made} wrong copies were made, one fault each. "
                   f"The check refused {made - flagged - through}, flagged {flagged} for the person who merges and let {through} pass with nothing said. "
                   f"{true} true lines were also added, one to a copy, and {alarms} of them raised a wrong alarm. "
                   "A flag stops nothing, and what is not flagged has not been found right. It has only not been read. "
                   "The faults and the true lines were written by the person who wrote the check and by its reviewers, "
                   "so real mistakes may be missed more often than this."), END]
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
        moved = gone + [f"{pack}: as saved: was {old['packs'][pack].get('as_saved')}, is {row['as_saved']}" for pack, row in v["packs"].items()
                        if old["packs"][pack].get("as_saved") != row["as_saved"]]
        moved += [f"{pack}: {name}: was {was}, is {row['faults'].get(name, 'no longer a fault')}" for pack, row in v["packs"].items()
                  for name, was in old["packs"].get(pack, {}).get("faults", {}).items() if row["faults"].get(name) != was]
        moved += [f"{pack}: {name}: was {was}, is {row['true_lines'].get(name, 'no longer a true line')}" for pack, row in v["packs"].items()
                  for name, was in old["packs"].get(pack, {}).get("true_lines", {}).items() if row["true_lines"].get(name) != was]
        stale = [] if REPLAY.is_file() and REPLAY.read_text(encoding="utf-8") == kept else ["packs/replay.json is not what the check says today"]
        stale += [] if README.read_text(encoding="utf-8") == readme else ["the table in README.md is not what the check says today"]
        for line in moved + stale:
            print(line, file=sys.stderr)
        if moved or stale:
            print("Run `python replay.py` and commit the result, so the change in verdicts can be read.", file=sys.stderr)
            return 1
        print(f"{len(v['packs'])} saved packs and {len(FAULTS)} faults: the kept verdicts are what the check says today.")
        # A pack the weekly job added is replayed here and shown, and it does not fail the check. The job is paid and
        # does not write the kept file, so its pull request must not turn red for it.
        new = verdicts({p.name for p in saved()} - set(old["packs"]))
        for pack, row in new["packs"].items():
            _, made, flagged, through = counts({"packs": {pack: row}})
            print(f"Not in the kept file yet: {pack}. As saved it {row['as_saved']}. Of {made} wrong copies the check flagged {flagged} "
                  f"and let {through} pass with nothing said. "
                  "Run `python replay.py` to keep it.")
        return 0
    REPLAY.write_text(kept, encoding="utf-8")
    README.write_text(readme, encoding="utf-8")
    print(f"Wrote packs/replay.json and the table in README.md for {len(v['packs'])} saved packs.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
