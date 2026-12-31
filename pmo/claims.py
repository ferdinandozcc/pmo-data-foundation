"""What a pack says of one initiative, read against that initiative's own line in the forecast.

The grounding check asks whether a figure is in the facts. This asks whether it is the figure of the initiative the
sentence is about. Only claims of a known kind are read: the chance of meeting the target, the target date, the P50
and P85 dates, and the status. Anything else in the sentence is left to the grounding check and to the reader.

A sentence that makes such a claim and names two initiatives, or none that can be told, is reported as not read. It
is never taken as right. Nothing here refuses a pack: the result is a list for the person who merges.
"""
from __future__ import annotations

import re

ISO = r"(\d{4}-\d{2}-\d{2})"
N = r"(\d+(?:\.\d+)?)"
STATUS = r"(off[ -]track|at[ -]risk|on[ -]track)"
# Each kind of claim, the field of the forecast it is read against, and how it is written.
CLAIMS = (
    ("chance", "on_time_probability_pct", re.compile(rf"{N}\s*%\s+(?:chance|probability|likelihood)", re.I)),
    ("chance", "on_time_probability_pct", re.compile(rf"(?:chance|probability|likelihood)\s+(?:of|is|at)\s+{N}\s*%", re.I)),
    ("target", "target", re.compile(rf"(?:\bmeeting|\bmeet|\btarget(?:\s+date)?(?:\s+(?:of|is))?)\s+{ISO}", re.I)),
    ("p85", "p85", re.compile(rf"(?:\bP85|85%\s+confidence)(?:\s+date)?(?:\s+(?:of|is))?:?\s+{ISO}", re.I)),
    ("p50", "p50", re.compile(rf"(?:\bP50|50%\s+confidence)(?:\s+date)?(?:\s+(?:of|is))?:?\s+{ISO}", re.I)),
)
# A status is read where it is plainly said of the initiative: at the head of the sentence, or after "is".
OPENS = re.compile(rf"^[\s>*#\-\d.)]*\**\s*(?:status:\s*)?{STATUS}\b", re.I)
IS = re.compile(rf"\bis\s+(?:now\s+|still\s+)?{STATUS}\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


def cards(f: dict) -> list[dict]:
    """One card per initiative, from its own line of the forecast and nothing else."""
    return [{"id": x.get("initiative"), "name": x["name"], "status": x.get("status"), "target": x.get("target"), "p50": x.get("p50"),
             "p85": x.get("p85"), "on_time_probability_pct": x.get("on_time_probability_pct")} for x in f.get("forecast") or []]


def named(sentence: str, known: list[dict]) -> list[dict]:
    """The initiatives a sentence names, by full name or by identifier. A name inside a longer name counts once, as the longer."""
    left, found = sentence, []
    for card in sorted(known, key=lambda c: -len(c["name"])):
        by_name = re.compile(rf"(?<![A-Za-z0-9]){re.escape(card['name'])}(?![A-Za-z0-9])", re.I)
        by_id = re.compile(rf"(?<![A-Za-z0-9.]){re.escape(card['id'])}(?![A-Za-z0-9]|\.\d)") if card["id"] else None
        if by_name.search(left) or (by_id and by_id.search(left)):
            found.append(card)
            left = by_name.sub(" ", left)
    return found


def _same(kind: str, said: str, held) -> bool:
    if held is None:
        return False
    if kind == "chance":
        return float(said) == float(held)
    if kind == "status":
        return said.lower().replace("-", " ") == str(held).lower()
    return said == str(held)


def read(narrative: str, f: dict) -> list[dict]:
    """Every claim of a known kind that is not what the forecast says of the initiative, and every one that could not be read."""
    known, out = cards(f), []
    for number, line in enumerate(narrative.splitlines(), 1):
        for sentence in SENTENCE.split(line):
            said = [(kind, field, m.group(1)) for kind, field, rx in CLAIMS for m in rx.finditer(sentence)]
            said += [("status", "status", m.group(1)) for rx in (OPENS, IS) for m in rx.finditer(sentence)]
            if not said:
                continue
            about = named(sentence, known)
            if len(about) != 1:
                if about:                                     # with no initiative named, the claim is about something else
                    out.append({"line": number, "kind": "not read", "said": sentence.strip(),
                                "why": "the sentence names " + " and ".join(c["name"] for c in about)})
                continue
            card = about[0]
            for kind, field, value in dict.fromkeys(said):
                if not _same(kind, value, card[field]):
                    out.append({"line": number, "kind": kind, "initiative": card["name"], "said": value,
                                "facts": card[field] if card[field] is not None else "nothing"})
    return out
