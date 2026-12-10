# Case study: Billing slips, and the PMO's week

Fictional company and data: a core-insurance software vendor with five insurers going live in 2027. The workflow runs, pull requests and model costs are real.

## The situation

On Thursday 10 December the daily forecast gave Billing performance and scale a 0% chance of its 5 February date. Two insurers depended on it: re-dated as it stood, Nordhavn Mutual's go-live would move 7 weeks and Vistula Life's 12. The question for the PMO was not whether Billing was late, but how fast the right people could hear it, choose an option and tell the customers, without a status meeting.

## The week, step by step

| Step | What happened | Where to see it |
|---|---|---|
| Make the work visible | Seven issues under one milestone, each with what done means | [Milestone](https://github.com/ferdinandozcc/pmo-data-foundation/milestone/1), [#27](https://github.com/ferdinandozcc/pmo-data-foundation/issues/27) |
| Signal | The daily check opened an issue for each owner with the evidence. Nothing went to leadership first | [#24](https://github.com/ferdinandozcc/pmo-data-foundation/issues/24), [#25](https://github.com/ferdinandozcc/pmo-data-foundation/issues/25) |
| Diagnose | A pre-mortem turned the warning into three causes, each with an owner and a date in the RAID log | [#34](https://github.com/ferdinandozcc/pmo-data-foundation/pull/34) |
| Options | A memo put three costed options in front of the forum, with the odds of each computed in code, not by the model | [Memo](decisions/2026-12-10-I5.md) |
| Decide | The forum deferred release automation one quarter, which keeps both insurers on their dates without cutting their scope. The log records why, who decided, five actions with owners and dates, and a trigger to reopen it if the odds fall below 70% | [Decision log](decisions/log.json), [#37](https://github.com/ferdinandozcc/pmo-data-foundation/pull/37) |
| Tell the customers | Notes to Nordhavn Mutual and Vistula Life that their go-lives hold, approved before sending. Vistula's margin is 3 days, so its note promises a second confirmation after the review on 8 January | [#40](https://github.com/ferdinandozcc/pmo-data-foundation/pull/40) |
| Close the loop | The steering pack reports the decision and its actions instead of asking again, and every AI use has a cost, an effect and its controls | [#42](https://github.com/ferdinandozcc/pmo-data-foundation/pull/42), [AI tab](https://ferdinandozcc.github.io/pmo-data-foundation/#ai) |

From the first signal to a decision with owners took one afternoon. The insurers heard from us the same day that their dates hold, before any rumour reached them.

## What the AI did, and what it cost

The model drafts. Code computes every number, threshold and option, and a person approves anything that reaches leadership or a customer. Every draft passes a grounding check that fails on any number or date that is not in the data.

By the end of 10 December, nine steering pack runs had cost $1.70 in total, including two failed runs on the first day: roughly 40 cents for each pack a person approved. Seven questions to Ask the portfolio cost $0.55. The live figures are in the [AI value ledger](https://ferdinandozcc.github.io/pmo-data-foundation/#ai), refreshed from the Actions logs every Monday. The decision memo and the early warning use no model at all, because a rule in code is cheaper and easier to audit.

## Retrospective

**What worked**
- Telling the owner before the forum. The owner had a plan by the time leadership saw the risk.
- Options computed in code. The forum argued about trade-offs, not about whose numbers were right.
- Showing the PMO's own work in the issues. Nobody had to ask for a status update.

**What broke**
- The first live pack took four runs and six pull requests. The gate could not block a failing pack until `pipefail` was set. [Postmortem](postmortems/2026-12-08-first-live-steering-pack.md)
- The 10 December pack asked the forum to decide Billing a day after it was decided. The pack read the portfolio but not the decision log. Fixed in #42, and the grounding check now fails a pack that misses an open decision.
- AI in Billing made the team slower, not faster: cycle time went up 70% after the team adopted AI-drafted migration scripts. Nobody would have noticed without a baseline.

**What I would change**
- Put the decision log into the pack from the first day. A PMO that records decisions but does not report them makes leadership decide twice.
- Agree the AI controls by risk class before the first pilot, not after. The ledger now holds a high-risk use until its controls are in place.
- Run the customer notes from the same facts as the pack from the start, so the date an insurer hears is always the date the forum agreed.
