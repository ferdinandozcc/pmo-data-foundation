# Pre-mortem

Before a date is committed, imagine it has already passed and the work has failed. Then ask why. People raise risks in a pre-mortem that they would never raise in a planning meeting, because nobody is being accused of anything yet. It moves risk management from reacting to issues to planning ahead of them.

**When.** Before every quarterly commitment, before each release go/no-go, and before any date promised to a customer. 20 to 30 minutes per initiative.

**Who.** The product owner, the Engineering Manager, a lead developer, anyone from a team it depends on, and the PMO to facilitate.

## The meeting

1. **Set the scene (1 minute).** "It's the target date and this has failed. What happened?"
2. **Write alone, in silence (5 minutes).** Everyone lists reasons on their own, so the most senior voice doesn't set the list.
3. **Read out and group (8 minutes).** Dependencies, capacity, scope, data, vendors, customer dates, people.
4. **Add what the data already says (3 minutes).** The PMO shares the data-driven starter for this initiative (below). Anything new joins the list.
5. **Score and choose (5 minutes).** Likelihood times impact, 1 to 5 each. Keep the top three.
6. **Turn each into a plan item (8 minutes).** An owner, a date, and one of three things: a mitigation, an early signal to watch, or a change to the plan now (move a dependency earlier, add a buffer, cut scope).

**Same day.** The top three go into the RAID log with their owners, a plan item and a date to report back. The date is committed only after that.

**Next forum.** If the pre-mortem shows the date won't hold, run the Decision memo workflow for the initiative. It writes three options, each costed and rerun through the forecast, and recommends one by a fixed rule. The fewest customer weeks lost comes first, then no scope cut from what customers were promised, then the highest chance of the date. The memo arrives as a pull request. Merging it means it goes to the forum as written, and the forum still decides.

## The data-driven starter

`premortem` in `pmo/premortem.py` (also an MCP tool, and available in the Ask the portfolio workflow) lists the failure modes the delivery data already points to for one initiative, each with its evidence and a suggested plan item:

| Category | What the data checks |
|---|---|
| Schedule | The chance of the target date from the Monte Carlo forecast |
| Dependency | Whether what it waits for lands after it is needed |
| Flow | Work in progress for more than 14 days |
| Capacity | Demand above net capacity, and support above the agreed share |
| Known risk | Open RAID items for the initiative |
| Data | Teams whose source data is incomplete, so the forecast itself is at risk |
| Customer | Insurers whose go-live moves |

The starter is shared after people have written their own reasons, not before, so it adds to the room's thinking instead of replacing it. The data can't see vendors, morale, unclear requirements or decisions waiting on people. Those are the room's job.

## Afterwards

The early-warning tab asks the same question every sprint, from the data: forecast odds dropping, work ageing, a dependency landing late. A pre-mortem is the meeting; early warning keeps it running.
