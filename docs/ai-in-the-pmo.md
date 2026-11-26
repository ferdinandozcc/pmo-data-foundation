# AI in the PMO: use cases, controls and how to scale them

## Use cases, in the order I'd pilot them
1. **Steering pack and status drafts** from the facts in the data (this repo). Low risk, saves hours every cycle.
2. **Delivery forecasting** with Monte Carlo on each team's own throughput, replacing date estimates (this repo).
3. **Early-warning signals:** ageing WIP, dependency risk, scope growth, flagged before the steering forum.
4. **RAID upkeep:** propose new risks and owner reminders from Jira and meeting notes; a person accepts or rejects.

## Controls (non-negotiable)
- **The model writes sentences, not numbers.** Every number and date in a draft must exist in the facts, or the build fails (`pmo/steering.py`, `check`).
- **Human review:** nothing is sent until the PMO lead approves it.
- **Data protection:** only aggregated delivery data goes to the model; no personal data; GDPR and the company's AI and information-security policies apply.
- **Measured impact:** each pilot is judged on hours saved and forecast accuracy against the baseline, then scaled or stopped.
