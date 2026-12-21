"""The look-back reads the facts each pack was written from. It never needs a model and never invents an outcome."""
import json
from datetime import date

from pmo import lookback as lb


def row(iid, p85, odds=60, left=10):
    return {"initiative": iid, "name": f"Initiative {iid}", "remaining_items": left, "target": "2027-03-19",
            "p50": "2027-02-01", "p85": p85, "on_time_probability_pct": odds, "status": "at risk"}


def pack(day, *rows, as_of=None):
    return (date.fromisoformat(day), {"as_of": as_of or day, "forecast": list(rows)})


def test_the_first_pack_has_nothing_to_look_back_on():
    result = lb.lookback([pack("2026-12-08", row("I1", "2027-03-21"))])
    assert result["packs"] == 1 and result["hit_rate_p85_pct"] is None
    assert "first pack" in lb.render(result)


def test_a_pack_whose_forecast_did_not_move_is_called_stale():
    same = [row("I1", "2027-03-21"), row("I2", "2027-03-07", 97)]
    result = lb.lookback([pack("2026-12-08", *same, as_of="2026-11-27"), pack("2026-12-15", *same, as_of="2026-11-27")])
    assert result["stale"] and result["moves"] == []
    assert "Nothing moved" in lb.render(result)
    moved = lb.lookback([pack("2026-12-08", *same, as_of="2026-11-27"), pack("2026-12-15", *same, as_of="2026-12-11")])
    assert not moved["stale"]                             # new data that gives the same forecast is not stale


def test_moves_are_reported_per_initiative_with_their_direction():
    result = lb.lookback([pack("2026-12-08", row("I1", "2027-03-21", 56, 40), row("I2", "2027-03-07", 97, 22)),
                          pack("2026-12-15", row("I1", "2027-04-04", 41, 36), row("I2", "2027-03-07", 97, 22))])
    assert result["moves"] == [{"initiative": "I1", "name": "Initiative I1", "p85_moved_days": 14,
                                "odds_moved_points": -15, "items_closed": 4}]
    text = lb.render(result)
    assert "85% date 14 days later" in text and "odds down 15 points" in text and "4 items closed" in text
    assert "Initiative I2" not in text                    # what didn't move is not listed


def test_the_hit_rate_counts_only_forecasts_that_have_an_outcome():
    snaps = [pack("2026-12-01", row("I1", "2026-12-20"), row("I2", "2026-12-10"), row("I3", "2027-03-01")),
             pack("2026-12-08", row("I1", "2026-12-20"), row("I2", "2026-12-10"), row("I3", "2027-03-01")),
             pack("2026-12-15", row("I1", "2026-12-20"), row("I3", "2027-03-01")),       # I2 finished: after its 85% date
             pack("2026-12-22", row("I3", "2027-03-01"))]                                 # I1 finished: after 20 Dec too
    result = lb.lookback(snaps)
    # I2 was forecast twice and I1 three times before finishing. I3 has no outcome, so it is not counted at all.
    assert result["resolved"] == 5 and result["within_p85"] == 0 and result["hit_rate_p85_pct"] == 0
    early = [pack("2026-12-01", row("I1", "2026-12-20")), pack("2026-12-08", row("I2", "2027-01-01"))]
    assert lb.lookback(early)["within_p85"] == 1 and lb.lookback(early)["hit_rate_p85_pct"] == 100
    assert "No forecast can be checked" in lb.render(lb.lookback(snaps[:2]))


def test_the_example_pack_is_not_a_forecast_anyone_was_given(tmp_path):
    for name in ("2026-11-27-example", "2026-12-08", "2026-12-15"):
        (tmp_path / f"{name}.facts.json").write_text(json.dumps({"as_of": "2026-11-27", "forecast": [row("I1", "2027-03-21")]}))
    assert [d.isoformat() for d, _ in lb.snapshots(tmp_path)] == ["2026-12-08", "2026-12-15"]
    assert lb.main([str(tmp_path)]) == 0


def test_the_committed_packs_can_be_read():
    result = lb.lookback(lb.snapshots())
    assert result["packs"] >= 2 and isinstance(lb.render(result), str)
