"""Steering pack: facts computed from the data, narrative written by a template or by Claude,
and a grounding check before a person reviews it.

The rule: the model may write sentences, never numbers it did not get from the facts.
"""
import json
import os
import re

from . import claims
from . import metrics as m
from .forecast import forecast
from .model import REVIEW


def facts(p, today=None):
    import datetime

    from . import ai_ledger, decisions
    from .operating import data_quality
    from .planning import customer_impact
    fc = forecast(p)
    impact = m.ai_impact(p)
    log = decisions.status(decisions.load(), today or datetime.date.today())
    reg, runs = ai_ledger.load()
    led = ai_ledger.ledger(reg, runs, impact)
    return {
        "as_of": p.as_of.isoformat(),
        "sprint": m.current_sprint(p),
        "predictability": m.predictability(p),
        "flow": m.flow(p),
        "quality": m.quality(p),
        "investment": m.investment_allocation(p),
        "capacity": m.capacity(p),
        "demand_vs_capacity": m.demand_vs_capacity(p),
        "forecast": fc,
        "raid": m.raid(p),
        "benefits": m.benefits(p),
        "alignment": m.strategic_alignment(p),
        "capitalisation": m.capitalisation(p), "ai_impact": impact,
        # what the forum already decided, so the pack reports actions instead of asking again
        "decision_log": {"decisions": [{k: d[k] for k in ("id", "question", "chosen", "decided_by", "review_date", "state",
                                                          "open_actions", "overdue_actions")} for d in log["decisions"]],
                         # every open action, so the pack reports it under its decision and never asks for it again
                         "open_actions": [{k: a[k] for k in ("id", "decision", "action", "owner", "due", "state")}
                                          for a in log["actions"] if a["state"] != "done"],
                         "overdue_actions": [{k: a[k] for k in ("id", "action", "owner", "due", "days_overdue")}
                                             for a in log["actions"] if a["state"] == "overdue"]},
        "ai_ledger": {"spend_eur_month": led["spend_eur_month"], "decisions": led["decisions"],
                      "held": [{"id": r["id"], "name": r["name"], "why": r["why"]} for r in led["rows"] if r["decision"] == "Hold"]},
        # so an answer quoting a customer's go-live or a team's data completeness can be checked too
        "customers": customer_impact(p, fc), "data_quality": data_quality(p),
    }


def template_narrative(f):
    """Deterministic draft, used offline and as the baseline the AI version must beat."""
    fc = f["forecast"]
    off = [x for x in fc if x["status"] == "off track"]
    risk = [x for x in fc if x["status"] == "at risk"]
    pred = f["predictability"]["average_pct"]
    top = f["raid"][0]
    overloaded = [t for t, v in f["demand_vs_capacity"].items() if v["load_pct"] > 110]
    lines = [
        f"Portfolio status at sprint {f['sprint']} ({f['as_of']}).",
        f"Predictability: teams delivered {pred}% of committed points over the last six sprints.",
    ]
    for x in off:
        lines.append(f"Off track: {x['name']} has a {x['on_time_probability_pct']}% chance of meeting {x['target']}; "
                     f"85% confidence date is {x['p85']}.")
    for x in risk:
        lines.append(f"At risk: {x['name']}, {x['on_time_probability_pct']}% chance of meeting {x['target']}.")
    if overloaded:
        lines.append("Demand exceeds capacity over the next six sprints for: " + ", ".join(overloaded) + ".")
    lines.append(f"Top RAID item ({top['id']}, score {top['score']}): {top['description']}. Owner: {top['owner']}.")
    log = f.get("decision_log", {})
    for d in log.get("decisions", []):
        lines.append(f"Decided ({d['id']}): {d['chosen']}. {d['open_actions']} actions open, {d['overdue_actions']} overdue; "
                     f"review on {d['review_date']}.")
        for act in log.get("open_actions", []):
            if act["decision"] == d["id"]:
                lines.append(f"  Open action {act['id']}, {act['owner']}, due {act['due']}: {act['action']}.")
    decided = " ".join(d["question"] for d in log.get("decisions", []) if d["state"] != "done")
    pending = [x["name"] for x in off if x["name"] not in decided]
    lines.append("Decisions needed: " + (f"re-scope or re-date {', '.join(pending)}, and " if pending else "")
                 + "confirm capacity trade-offs.")
    return "\n".join(lines)


PROMPT = """You write the weekly steering summary for a software product portfolio.
Use ONLY the facts in the JSON. Do not invent numbers, dates or names. Every number you write must appear in the JSON.
Write every date as YYYY-MM-DD, every identifier exactly as the JSON has it, and a negative number with its minus sign.
Lead with decisions the steering forum must take. Mention every initiative whose status is "off track" or "at risk",
and the highest-scoring RAID item. Plain English, at most 180 words.

FACTS:
{facts}"""


def llm_narrative(f):
    import anthropic
    client = anthropic.Anthropic()
    kw = dict(model=os.getenv("PMO_MODEL", "claude-haiku-5-5"), max_tokens=1500,
              messages=[{"role": "user", "content": PROMPT.format(facts=json.dumps(f))}])
    try:
        msg = client.messages.create(thinking={"type": "disabled"}, **kw)
    except Exception as e:
        if "thinking" not in str(e).lower() and not isinstance(e, TypeError):
            raise
        msg = client.messages.create(**kw)
    return "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "text") == "text").strip()


NUM = re.compile(r"\d+(?:\.\d+)?")
ISO = re.compile(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])")
STAMP = re.compile(r"(?<![\d-])\d{4}-\d{2}-\d{2}T[\d:.]+(?:Z|[+-]\d{2}:?\d{2})?")   # a time in the facts states no number
# A token that mixes letters and digits: R8, D1.5, p85, V2, 1e3, 5k, ISO27001. It is read whole, never for its digits.
MIXED = re.compile(r"(?<![A-Za-z0-9.])(?=[A-Za-z0-9.]*[A-Za-z])(?=[A-Za-z0-9.]*\d)[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*(?![A-Za-z0-9])")
PERCENTILE = re.compile(r"p(\d{1,2}|100)", re.I)          # the key p85 states the number 85, and no other key states one
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
MONTH = {name: i for i, name in enumerate(_MONTHS, 1)} | {name[:3]: i for i, name in enumerate(_MONTHS, 1)} | {"sept": 9}
# A month is read only with its capital, so that "may 3 teams" is not a date.
_M = "(" + "|".join(name.capitalize() for name in sorted(MONTH, key=len, reverse=True)) + r")\.?"
_D = r"(\d{1,2})(?:st|nd|rd|th)?"
# How a date may be written in words, most complete first: 19 March 2027, March 19, 2027, March 2027. A date with no year is
# not read as one, because "in April 18 teams" would hide a count of 18.
WRITTEN = tuple((re.compile(rx), order) for rx, order in (
    (rf"\b{_D}\s+(?:of\s+)?{_M}\s+(\d{{4}})\b", "dmy"), (rf"\b{_M}\s+{_D},?\s+(\d{{4}})\b", "mdy"), (rf"\b{_M}\s+(?:of\s+)?(\d{{4}})\b", "my")))
PERIOD = re.compile(r"(?<![A-Za-z0-9.])([QH])([1-4])(?:\s+(?:of\s+)?(\d{4}))?(?![A-Za-z0-9]|\.\d)")   # Q1 2027, H2: a stretch of the calendar
YEAR_MONTH = re.compile(r"(?<![\d-])(\d{4})-(\d{2})(?![\d-])")       # 2027-03, a month written in digits
ORDINAL = re.compile(r"(?<![A-Za-z0-9.])(\d+)(?:st|nd|rd|th)\b")        # 13th states 13
SIGNED = re.compile(r"(?:(?<![A-Za-z0-9.])([-\u2212]))?(?<![\d.])(\d+(?:\.\d+)?)")


def _plain(text):
    """The text with every ISO date and every token of letters and digits taken out, so only loose numbers are left."""
    return THOUSANDS.sub("", MIXED.sub(" ", ISO.sub(" ", text)))


def _numbers_in(obj):
    """The numbers the facts state: every numeric value, the numbers in the words of a value, the number a percentile
    key names (p85 states 85) and the year of a date. The day and month of a date, the digits of an identifier and the
    digits in any other key are not numbers the facts state, so they do not make a count true."""
    out: set[str] = set()

    def walk(x):
        if isinstance(x, dict):
            for key, value in x.items():
                named = PERCENTILE.fullmatch(str(key))
                if named:
                    out.add(named.group(1))
                walk(value)
        elif isinstance(x, list | tuple):
            for value in x:
                walk(value)
        elif isinstance(x, bool) or x is None:
            return
        elif isinstance(x, int | float):
            out.update(NUM.findall(json.dumps(x)))
        elif isinstance(x, str):
            out.update(m.group(1) for m in ISO.finditer(x))
            out.update(NUM.findall(_plain(STAMP.sub(" ", x))))

    walk(obj)
    return out


def _tokens_in(obj):
    """Every token of letters and digits the facts hold, in capitals, so the key p85 answers for P85."""
    return {t.upper() for t in MIXED.findall(json.dumps(obj).replace("_", " "))}


def _dates_in(obj):
    return {(int(y), int(m), int(d)) for y, m, d in ISO.findall(json.dumps(obj))}


def _written_dates(text, held):
    """Dates written in words. Each has to be a date of the facts, as far as it goes: day, month and year, or the part
    of them that is written. Returns the ones that are not, and the text without any of them."""
    bad = []

    def judge(order):
        def one(m):
            g = dict(zip(order, m.groups(), strict=True))        # "dmy" names the groups in the order they were written
            day, month, year = g.get("d"), g["m"], g["y"]
            want = (int(year) if year else None, MONTH[month.lower()], int(day) if day else None)
            if not any(all(w is None or w == h for w, h in zip(want, (y, mo, d), strict=True)) for y, mo, d in held):
                bad.append(" ".join(m.group(0).split()))
            return " "
        return one

    for rx, order in WRITTEN:
        text = rx.sub(judge(order), text)
    return bad, text


def _periods(text, held):
    """Quarters and halves. Q1 2027 is true when a date of the facts falls in it, and Q1 alone when one falls in a first quarter."""
    bad = []

    def one(m):
        kind, n, year = m.group(1), int(m.group(2)), m.group(3)
        months = range(3 * n - 2, 3 * n + 1) if kind == "Q" else range(6 * n - 5, 6 * n + 1)
        if not any(mo in months and (year is None or y == int(year)) for y, mo, _ in held):
            bad.append(" ".join(m.group(0).split()))
        return " "

    text = PERIOD.sub(one, text)

    def month(m):
        if not any((y, mo) == (int(m.group(1)), int(m.group(2))) for y, mo, _ in held):
            bad.append(m.group(0))
        return " "

    return bad, YEAR_MONTH.sub(month, text)


def _only_negative(obj):
    """The numbers the facts hold below zero and never above it. Such a number is true only with its minus sign."""
    below, above = set(), set()

    def walk(x):
        if isinstance(x, dict):
            for value in x.values():
                walk(value)
        elif isinstance(x, list | tuple):
            for value in x:
                walk(value)
        elif isinstance(x, int | float) and not isinstance(x, bool):
            (below if x < 0 else above).add(abs(float(x)))

    walk(obj)
    return below - above, below


def _there(identifier, text):
    """Whether the identifier is in the text as itself, so that D1.5, D1-5 or D10 does not answer for D1."""
    return re.search(rf"(?<![A-Za-z0-9._-]){re.escape(identifier)}(?![A-Za-z0-9_]|[.-][A-Za-z0-9])", text) is not None


def check(narrative, f, full_pack=True):
    """Grounding eval: no number, date, period or token of letters and digits that isn't in the facts, and no number is
    allowed by name. For a full steering pack (the default), every off-track or at-risk initiative, the top RAID item
    and every open decision in the log must also be covered; a short answer is only checked for what it states.
    Everything refused is listed under `ungrounded_numbers`. The name is older than the dates and identifiers in it,
    and it is kept because every saved pack keeps this result beside it."""
    held, fact_text = _dates_in(f), json.dumps(f)
    bad = [m.group(0) for m in STAMP.finditer(narrative) if m.group(0) not in fact_text]      # a time is true only as the facts write it
    rest = STAMP.sub(" ", narrative)
    bad += ["-".join(m.groups()) for m in ISO.finditer(rest) if tuple(int(x) for x in m.groups()) not in held]
    words, rest = _written_dates(ISO.sub(" ", rest), held)
    periods, rest = _periods(rest, held)
    rest = ORDINAL.sub(r"\1", rest)
    tokens = sorted({t for t in MIXED.findall(rest) if t.upper() not in _tokens_in(f)})
    stated = {float(n) for n in _numbers_in(f)}
    only_negative, negative = _only_negative(f)
    loose = set()
    for sign, n in SIGNED.findall(_plain(rest)):
        value = float(n)
        if len(n) > 1 and n[0] == "0" and n[1] != ".":
            loose.add(n)                                     # 03 is not how the facts write 3
        elif sign and value not in negative:
            loose.add("-" + n)                               # a minus the facts do not have
        elif value not in stated or (not sign and value in only_negative):
            loose.add(n)                                     # in no fact, or in the facts only below zero and written without its minus
    ungrounded = sorted(set(bad) | set(words) | set(periods) | set(tokens) | loose)
    # What the pack says of one initiative that is not what the forecast says of it. It is listed for the person who
    # merges and does not refuse the pack. The key is there only when there is something to read.
    to_read = claims.read(narrative, f)
    if not full_pack:
        return {"passed": not ungrounded, "ungrounded_numbers": ungrounded} | ({"to_read": to_read} if to_read else {})
    must = [x["name"] for x in f.get("forecast") or [] if x["status"] in ("off track", "at risk")]
    missing = [n for n in must if n.lower() not in narrative.lower()]
    top = (f.get("raid") or [None])[0]                    # the top risk is covered by its identifier or by the opening of its description
    top_missing = top is not None and not _there(top["id"], narrative) and top["description"][:30].lower() not in narrative.lower()
    open_decisions = [d["id"] for d in f.get("decision_log", {}).get("decisions", []) if d["state"] != "done"]
    missing_decisions = [d for d in open_decisions if not _there(d, narrative)]
    passed = not ungrounded and not missing and not top_missing and not missing_decisions
    out = {"passed": passed, "ungrounded_numbers": ungrounded, "missing_initiatives": missing,
           "top_risk_missing": top_missing}
    if open_decisions:
        out["missing_decisions"] = missing_decisions
    if to_read:
        out["to_read"] = to_read
    return out


def build_pack(p, use_llm=False):
    f = facts(p)
    text = llm_narrative(f) if use_llm else template_narrative(f)
    return {"facts": f, "narrative": text, "check": check(text, f),
            "review": REVIEW}
