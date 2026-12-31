"""Who decides what a pack asks to have decided, as a map of the company has it.

A pack ends with the decisions it needs. The facts say who owns a risk. They do not say who can decide about it, and
the two are often not the same role. A map of the company can say who decides, and whether the team concerned has
confirmed that. This reads the lines under "Decisions needed", finds what each one names, and sets what the facts say
beside what the map says.

Three rules. The facts win on who owns a thing and on whether it exists. The map wins on who decides. Where the two
differ on a field they share, both are listed and neither is chosen.

Nothing here refuses a pack. The result is a list for the person who merges. A line names a thing only by an identifier
the facts hold or by a name the facts or the map hold, and what a line says about who decides is never taken from the
line. Standard library only, and it calls nothing.
"""
from __future__ import annotations

import re

SCHEMA = 1
STATES = ("confirmed", "proposed")                  # what a map may say of a decider it names
KINDS = ("number", "work", "team", "data")
HEAD = re.compile(r"^\s*(?:#+\s*|\*\*)?decisions?\s+needed\b[^\n]*$", re.I | re.M)
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
IDENT = re.compile(r"(?<![A-Za-z0-9.-])([A-Z]{1,3}\d{1,4})(?![A-Za-z0-9]|[.-]\d)")
MOST = 6                                            # a line that names more than this is not read
SHOWN = 160


class Unreadable(ValueError):
    """The copy of the map is not in the form this reader knows."""


def read(doc: object) -> dict[str, dict]:
    """The things of a map by identifier, or Unreadable. Nothing is filled in: a field that is missing is refused."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise Unreadable(f"it is not schema {SCHEMA}")
    if doc.get("fictional") is not True and doc.get("fictional") is not False:
        raise Unreadable("it does not say whether the company is fictional")
    things: dict[str, dict] = {}
    for t in doc.get("things") if isinstance(doc.get("things"), list) else [None]:
        if not isinstance(t, dict) or set(t) != {"id", "kind", "name", "also", "owned_by", "decided_by", "state", "confirmed_on", "confirms"}:
            raise Unreadable("a thing does not have exactly the fields of the schema")
        texts = [t["id"], t["name"], *(t["also"] if isinstance(t["also"], list) else [None])]
        if not all(isinstance(x, str) and x.strip() and "\n" not in x for x in texts) or t["kind"] not in KINDS or t["id"] in things:
            raise Unreadable(f"a thing has no usable name, an unknown kind or an identifier used twice: {str(t.get('id'))[:40]}")
        for key in ("owned_by", "decided_by", "confirmed_on", "confirms"):
            if t[key] is not None and not (isinstance(t[key], str) and t[key].strip() and "\n" not in t[key]):
                raise Unreadable(f"{t['id']}: {key} is neither a line of text nor empty")
        if (t["decided_by"] is None) != (t["state"] is None) or (t["state"] is not None and t["state"] not in STATES):
            raise Unreadable(f"{t['id']}: a decider has a state, confirmed or proposed, and no decider has none")
        if (t["state"] == "confirmed") != (t["confirmed_on"] is not None):
            raise Unreadable(f"{t['id']}: confirmed has a day, and nothing else has one")
        things[t["id"]] = t
    return things


def lines(pack: str) -> list[tuple[int, str]]:
    """The bullets under the heading "Decisions needed": (line number, text). They end at the first line that is no bullet."""
    found = HEAD.search(pack)
    if not found:
        return []
    out, number = [], pack.count("\n", 0, found.end()) + 1
    for raw in pack[found.end():].split("\n")[1:]:
        number += 1
        bullet = BULLET.match(raw)
        if bullet:
            out.append((number, bullet.group(1)))
        elif raw.strip():
            break
    return out


def known(facts: dict) -> dict[str, dict]:
    """What the facts hold that a line can name: every initiative, risk, decision and team, by identifier or name."""
    out: dict[str, dict] = {}
    for x in facts.get("forecast") or []:
        if x.get("initiative"):
            out[x["initiative"]] = {"kind": "initiative", "name": x.get("name"), "owner": x.get("owner"), "of": None}
    for x in facts.get("raid") or []:
        if x.get("id"):
            out[x["id"]] = {"kind": x.get("kind") or "risk", "name": None, "owner": x.get("owner"), "of": x.get("initiative")}
    for x in (facts.get("decision_log") or {}).get("decisions") or []:
        if x.get("id"):
            out[x["id"]] = {"kind": "decision", "name": None, "owner": x.get("decided_by"), "of": None}
    for name in facts.get("capacity") or {}:
        out.setdefault(name, {"kind": "team", "name": name, "owner": None, "of": None})
    return out


def _named(text: str, names: dict[str, str]) -> list[str]:
    """The things a line names: identifiers the facts hold first, then names, the longest first, each stretch of text once."""
    out, left = [], text
    for found in IDENT.finditer(text):
        if found.group(1) in names.values() and found.group(1) not in out:
            out.append(found.group(1))
    for name in sorted(names, key=lambda n: (-len(n), n)):
        pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])", re.I)
        if pattern.search(left):
            left = pattern.sub(lambda m: " " * len(m.group(0)), left)
            if names[name] not in out:
                out.append(names[name])
    return out


def _shown(text: str) -> str:
    """A line as it may be printed in a pull request: one line, no control character, no code fence, not too long."""
    clean = "".join(c if c.isprintable() else " " for c in text).replace("`", "'")
    return clean if len(clean) <= SHOWN else clean[:SHOWN - 1] + "…"


def who_decides(pack: str, facts: dict, things: dict[str, dict]) -> list[dict]:
    """One entry for each line under "Decisions needed": what it names, and for each thing who owns it by the facts,
    who decides by the map, and how far that is settled."""
    here = known(facts)
    in_map: dict[str, dict] = {}
    for t in things.values():
        for key in (t["id"], *t["also"]):
            in_map.setdefault(key.casefold(), t)
    names = {ident: ident for ident in here if here[ident]["kind"] != "team"}
    names |= {x["name"]: ident for ident, x in here.items() if x["name"]}
    for t in things.values():                       # another name the map gives a thing the facts hold under an identifier
        target = next((i for i in (t["id"], *t["also"]) if i in here), None)
        if target:
            names |= {other: target for other in (t["name"], *t["also"]) if other not in here}
    out = []
    for number, text in lines(pack):
        idents = _named(text, names)
        entry: dict = {"line": number, "text": _shown(text), "names": []}
        if not idents:
            entry["note"] = "names nothing the facts or the map know"
        elif len(idents) > MOST:
            entry["note"] = f"names {len(idents)} things, which is more than is read in one line"
        else:
            entry["names"] = [_one(ident, here, in_map) for ident in idents]
        out.append(entry)
    return out


def _one(ident: str, here: dict[str, dict], in_map: dict[str, dict]) -> dict:
    fact = here[ident]
    found, through = in_map.get(ident.casefold()), None
    if found is None and fact["name"]:
        found = in_map.get(fact["name"].casefold())
    if found is None and fact["of"]:                # a risk the map does not hold is decided where its initiative is
        found, through = in_map.get(fact["of"].casefold()), fact["of"]
    one = {"thing": ident, "kind": fact["kind"], "through": through if found else None, "owner": fact["owner"],
           "map_owner": found["owned_by"] if found else None, "decides": found["decided_by"] if found else None,
           "confirms": found["confirms"] if found else None}
    if found is None:
        one["state"] = "not in the map"
    elif through is None and fact["owner"] and found["owned_by"] and fact["kind"] != "decision" and fact["owner"] != found["owned_by"]:
        one["state"] = "in conflict"
    elif found["decided_by"] is None:
        one["state"] = "nobody named"
    else:
        one["state"] = found["state"]
    one["asks_another"] = bool(one["state"] in STATES and fact["owner"] and fact["kind"] != "decision" and fact["owner"] != found["decided_by"])
    return one


def said(entries: list[dict]) -> list[str]:
    """The entries as lines for the person who merges, the ones that change what to do first."""
    out = []
    for e in entries:
        if "note" in e:
            out.append(f"line {e['line']}: {e['note']}: \"{e['text']}\"")
        for n in e["names"]:
            what = n["thing"] + (f" (through {n['through']})" if n["through"] else "")
            if n["state"] == "not in the map":
                tail = "the map does not hold it"
            elif n["state"] == "in conflict":
                tail = f"the facts say {n['owner']} owns it and the map says {n['map_owner']}. Neither is taken"
            elif n["state"] == "nobody named":
                tail = "the map names nobody who decides" + (f". {n['confirms']} could say" if n["confirms"] else "")
            else:
                settled = "confirmed" if n["state"] == "confirmed" else "proposed, not confirmed" + (f" by {n['confirms']}" if n["confirms"] else "")
                tail = f"{n['decides']} decides ({settled})"
                if n["asks_another"]:
                    tail += f". The facts name {n['owner']} as owner, which is another role"
            out.append(f"line {e['line']}: {what}, {tail}")
    return out


def counts(entries: list[dict]) -> dict[str, int]:
    tally = {"confirmed": 0, "proposed": 0, "nobody named": 0, "in conflict": 0, "not in the map": 0, "not read": 0}
    for e in entries:
        tally["not read"] += "note" in e
        for n in e["names"]:
            tally[n["state"]] += 1
    return tally
