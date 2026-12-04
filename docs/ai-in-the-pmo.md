# AI in the PMO: use cases, controls and how to scale them

## How a use case earns its place
1. **Score it:** 2 × value + 2 × feasibility + data readiness minus risk, each 1 to 5 (`pmo/plan.py`).
2. **Baseline first:** measure today's number before building anything.
3. **Two-week pilot with human review,** against a threshold agreed before it starts.
4. **Decide:** scale, fix or stop. A pilot that misses the bar is stopped, not stretched.

## Use cases, in the order I'd pilot them
1. **Steering pack and status drafts** from the facts in the data (built in this repo). Scale only with at least 50% less time and zero ungrounded numbers.
2. **Delivery forecasting** with Monte Carlo on each team's own throughput (built in this repo). Scale only if the P85 date beats the committed date in 8 of 10 cases.
3. **Work-stream tagging of Jira tickets,** so the capacity split is trustworthy. Scale only at 90% agreement with a manual sample of 200 tickets.
4. **Early-warning signals:** ageing WIP, dependency risk, scope growth, flagged at least two sprints earlier, with no more than one false alarm in four.
5. **RAID upkeep:** drafts of new risks and actions from meeting notes; nothing enters the log without its owner.

The live version, with scores, baselines and controls, is the **AI in the PMO** tab of the dashboard.

## Measuring the gain, not claiming it
"AI made us X% faster" needs a baseline. For each team that adopts an AI practice, the dashboard compares cycle time and throughput before and after, and runs a permutation test. In the sample data one team's gain is confirmed (about a third faster, p = 0.005), one shows a smaller change that could still be noise, and one looks slower but not reliably so. All three are reported; only the first is a result.

## Controls (non-negotiable)
- **The model writes sentences, not numbers.** Every number and date in a draft must exist in the facts, or the build fails (`pmo/steering.py`, `check`).
- **Human review:** nothing is sent until the PMO lead approves it.
- **Approval by default, logged.** An agent acting on the PMO's behalf asks before every action; irreversible actions always need a person, even when routine ones are auto-approved; unattended runs never approve themselves; and every tool call is logged with who approved it. This is the pattern open-source agent harnesses such as OpenWorker use, and it gives the record of human oversight the EU AI Act asks for.
- **Agent output goes through the same gate as everything else.** Steering packs drafted by an agent on a schedule arrive as pull requests in `packs/`, and `check_packs.py` blocks any pack with a number that isn't in the facts (see `packs/README.md`).
- **Data protection:** only aggregated delivery data goes to the model; no personal data; GDPR and the company's AI and information-security policies apply.
- **Measured impact:** each pilot is judged on hours saved and forecast accuracy against the baseline, then scaled or stopped.
