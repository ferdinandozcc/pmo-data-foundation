"""What a pack says of one initiative, read against that initiative's own line in the forecast.

The grounding check asks whether a figure is in the facts. This asks whether it is the figure of the initiative the
words are about. Only claims of a known kind and wording are read: the chance of meeting the target, the target date,
the P50 and P85 dates, and the status. Anything else is left to the grounding check and to the reader.

A claim that cannot be given to one initiative is reported as not read. It is never taken as right. Nothing here
refuses a pack: the result is a list for the person who merges. What is not listed has not been found right. It has
only not been read.
"""
from __future__ import annotations

import re

ISO = r"(\d{4}-\d{2}-\d{2})"
N = r"(\d+(?:\.\d+)?)"
PCT = r"\s*(?:%|per\s?cent)"
WORD = r"(?:chance|probability|likelihood|odds)"
STATUS = r"(off[ -]track|at[ -]risk|on[ -]track)"
GLUE = r"(?:\s+(?:date|is|of|on|at|by|due|expected))*\s*:?\s*"
# Each kind of claim, the field of the forecast it is read against, and how it is written.
CLAIMS = (
    # 16% chance, but not a chance of something other than being on time, such as a 50% chance of being deferred
    ("chance", "on_time_probability_pct",
     re.compile(rf"{N}{PCT}\s+{WORD}\b(?!\s+(?:of|that|to)\s+(?!meet|hit|mak|land|deliver|finish|being\s+on\s+time|on.time))", re.I)),
    # a chance of 16%, probability: 16 per cent, an on-time probability of 0.5
    ("chance", "on_time_probability_pct", re.compile(rf"\b{WORD}\s*(?:of|is|:)?\s*{N}(?:{PCT}|(?=\s*(?:[,.;)]|$)))", re.I)),
    ("target", "target", re.compile(rf"\b{WORD}\s+of\s+(?:meeting|hitting|making)\s+{ISO}", re.I)),
    ("target", "target", re.compile(rf"\bmeet(?:ing|s)?\s+(?:its\s+|the\s+)?target{GLUE}{ISO}", re.I)),
    ("target", "target", re.compile(rf"(?<!meet\sits\s)(?<!meet\sthe\s)\btarget{GLUE}{ISO}", re.I)),
    ("p85", "p85", re.compile(rf"(?:\bP85|85th\s+percentile|85%\s+confidence){GLUE}{ISO}", re.I)),
    ("p50", "p50", re.compile(rf"(?:\bP50|50th\s+percentile|50%\s+confidence|\bmedian(?:\s+forecast)?){GLUE}{ISO}", re.I)),
)
# A status at the head of a line or clause is read only with its colon, as in "Off track: Billing".
OPENS = re.compile(rf"^\s*(?:[-*>#]+\s*|\d+[.)]\s+)*\**\s*(?:status\s*:\s*)?{STATUS}\**\s*:", re.I)
# Elsewhere a status is read only where it is said of the initiative itself: "Billing is now on track".
SAID_OF = r"(?:'s\s+status)?\s+(?:is|remains|stays)\s+(?:now\s+|still\s+|currently\s+)?(not\s+|no\s+longer\s+)?" + STATUS + r"\b"
SENTENCE = re.compile(r"(?<=[.!?])\s+")
CLAUSE = re.compile(r";\s*")
PRONOUN = re.compile(r"\b(?:it|its|they|their|this initiative)\b", re.I)


def cards(f: dict) -> list[dict]:
    """One card per initiative, from its own line of the forecast and nothing else."""
    return [{"id": x.get("initiative"), "name": x["name"], "status": x.get("status"), "target": x.get("target"), "p50": x.get("p50"),
             "p85": x.get("p85"), "on_time_probability_pct": x.get("on_time_probability_pct")} for x in f.get("forecast") or []]


def _patterns(card: dict) -> list[str]:
    """How an initiative is named: its full name, not as the start of a longer or hyphenated one, or its identifier."""
    out = [rf"(?<![A-Za-z0-9]){re.escape(card['name'])}(?![A-Za-z0-9]|-[A-Za-z0-9])"]
    if card["id"]:
        out.append(rf"(?<![A-Za-z0-9.-]){re.escape(card['id'])}(?![A-Za-z0-9]|[.-][A-Za-z0-9])")
    return out


def mentions(text: str, known: list[dict]) -> list[tuple[int, int, dict]]:
    """Where the text names an initiative: (start, end, card), in order. A name inside a longer name counts once, as the longer."""
    left, found = text, []
    for card in sorted(known, key=lambda c: -len(c["name"])):
        for pattern in _patterns(card):
            for m in re.finditer(pattern, left, re.I):
                found.append((m.start(), m.end(), card))
            left = re.sub(pattern, lambda m: " " * len(m.group(0)), left, flags=re.I)
    return sorted(found, key=lambda x: x[0])


def _same(kind: str, said: str, held) -> bool:
    if held is None:
        return False
    if kind == "chance":
        return float(said) == float(held)
    if kind == "status":
        return said.lower().replace("-", " ") == str(held).lower().replace("-", " ")
    return said == str(held)


def _one(named: list[tuple[int, int, dict]]) -> dict | None:
    distinct = {c["name"]: c for _, _, c in named}
    return next(iter(distinct.values())) if len(distinct) == 1 else None


def read(narrative: str, f: dict) -> list[dict]:
    """Every claim of a known kind that is not what the forecast says of the initiative, and every one that could not be read."""
    known, out = cards(f), []

    def listed(entry):
        if entry not in out:
            out.append(entry)

    for number, line in enumerate(narrative.splitlines(), 1):
        for sentence in SENTENCE.split(line):
            in_sentence = mentions(sentence, known)
            for clause in CLAUSE.split(sentence):
                here, shown = mentions(clause, known), " ".join(clause.split())
                found = [(m.start(), kind, field, m.group(1), False, None) for kind, field, rx in CLAIMS for m in rx.finditer(clause)]
                head = OPENS.search(clause)
                if head:
                    found.append((head.start(1), "status", "status", head.group(1), False, None))
                for _, end, card in here:                    # a status said of this initiative, in so many words
                    m = re.match(SAID_OF, clause[end:], re.I)
                    if m:
                        found.append((end, "status", "status", m.group(2), bool(m.group(1)), card))
                for at, kind, field, value, negated, card in sorted(found, key=lambda x: x[0]):
                    if card is None:
                        before = [c for start, _, c in here if start < at]
                        card = before[-1] if before else _one(here) if here else _one(in_sentence)
                    if card is None:
                        if here or in_sentence:
                            why = "it names " + " and ".join(dict.fromkeys(c["name"] for _, _, c in (here or in_sentence)))
                        elif PRONOUN.search(clause):
                            why = "it names no initiative"
                        else:
                            continue                         # with no initiative in sight, the claim is about something else
                        listed({"line": number, "kind": "not read", "why": why, "sentence": shown})
                    elif _same(kind, value, card[field]) is negated:
                        listed({"line": number, "kind": kind, "initiative": card["name"], "said": ("not " if negated else "") + value,
                                "facts": card[field] if card[field] is not None else "nothing", "sentence": shown})
    return out
