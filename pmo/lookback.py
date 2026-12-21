"""Was the last forecast right? The packs already keep the answer.

Every weekly pack is saved with the facts it was written from (`packs/<date>.facts.json`), so the forecast of each
week can be compared with the next one and, once an initiative has no committed work left, with what happened.

Three things come out, all computed here and none by a model:

  stale     the newest pack's forecast is the same, row for row, as the pack before it. Nothing moved on the board,
            so the pack is not news and the reviewer should know before reading it.
  moves     per initiative, how far the 85% date and the odds moved since the pack before.
  hit rate  of the forecasts whose initiative has since finished its committed work, how many finished on or before
            the 85% date they were given. A calibrated 85% date holds about 85 times in 100. With no finished
            initiative there is no rate, and none is shown.

An initiative counts as finished from the first pack whose forecast no longer lists it. That date is the pack's, so it
is at most a week later than the real one, which makes the rate slightly strict, never generous.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

PACKS = Path(__file__).resolve().parent.parent / "packs"


def snapshots(folder: Path = PACKS) -> list[tuple[date, dict]]:
    """(pack date, facts) for every real pack, oldest first. The example pack is not a forecast anyone was given."""
    found = []
    for path in sorted(folder.glob("*.facts.json")):
        stem = path.name.removesuffix(".facts.json")
        try:
            day = date.fromisoformat(stem)
        except ValueError:
            continue                                     # 2026-11-27-example and anything else that isn't a date
        found.append((day, json.loads(path.read_text())))
    return found


def _rows(facts: dict) -> dict[str, dict]:
    return {r["initiative"]: r for r in facts.get("forecast", [])}


def lookback(snaps: list[tuple[date, dict]]) -> dict:
    if len(snaps) < 2:
        return {"packs": len(snaps), "stale": False, "moves": [], "resolved": 0, "within_p85": 0, "hit_rate_p85_pct": None,
                "since": None, "latest": snaps[-1][0].isoformat() if snaps else None}
    (prev_day, prev), (last_day, last) = snaps[-2], snaps[-1]
    before, now = _rows(prev), _rows(last)
    moves = []
    for iid, row in now.items():
        old = before.get(iid)
        if old is None:
            continue
        slip = (date.fromisoformat(row["p85"]) - date.fromisoformat(old["p85"])).days
        odds = row["on_time_probability_pct"] - old["on_time_probability_pct"]
        done = old["remaining_items"] - row["remaining_items"]
        if slip or odds or done:
            moves.append({"initiative": iid, "name": row["name"], "p85_moved_days": slip, "odds_moved_points": odds,
                          "items_closed": done})
    stale = before == now and prev.get("as_of") == last.get("as_of")

    resolved = within = 0
    for k, (_, facts) in enumerate(snaps[:-1]):
        for iid, row in _rows(facts).items():
            finished = next((day for day, later in snaps[k + 1:] if iid not in _rows(later)), None)
            if finished is None:
                continue
            resolved += 1
            within += finished <= date.fromisoformat(row["p85"])
    return {"packs": len(snaps), "since": prev_day.isoformat(), "latest": last_day.isoformat(), "stale": stale,
            "moves": moves, "resolved": resolved, "within_p85": within,
            "hit_rate_p85_pct": round(100 * within / resolved) if resolved else None}


def render(result: dict) -> str:
    """The look-back as the reviewer of a pack reads it, in the pull request that carries the pack."""
    if result["packs"] < 2:
        return "### Look-back\nThis is the first pack, so there is no earlier forecast to compare it with.\n"
    lines = ["### Look-back", f"Compared with the pack of {result['since']}."]
    if result["stale"]:
        lines.append("**Nothing moved.** The forecast is the same, row for row, as in that pack, and the data carries the "
                     "same date. Check that the board is being updated before reading this pack as news.")
    for m in result["moves"]:
        parts = []
        if m["p85_moved_days"]:
            parts.append(f"85% date {abs(m['p85_moved_days'])} days {'later' if m['p85_moved_days'] > 0 else 'earlier'}")
        if m["odds_moved_points"]:
            parts.append(f"odds {'up' if m['odds_moved_points'] > 0 else 'down'} {abs(m['odds_moved_points'])} points")
        if m["items_closed"]:
            parts.append(f"{m['items_closed']} items closed" if m["items_closed"] > 0 else f"{-m['items_closed']} items added")
        lines.append(f"- {m['name']}: {', '.join(parts)}.")
    if result["resolved"]:
        lines.append(f"Of {result['resolved']} earlier forecasts whose work has since finished, {result['within_p85']} "
                     f"finished on or before their 85% date ({result['hit_rate_p85_pct']}%). A calibrated 85% date holds "
                     "about 85 times in 100.")
    else:
        lines.append("No forecast can be checked against an outcome yet: no initiative has finished its committed work "
                     f"across the {result['packs']} packs kept.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    result = lookback(snapshots(Path(args[0]) if args else PACKS))
    print(json.dumps(result, indent=1) if "--json" in args else render(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
