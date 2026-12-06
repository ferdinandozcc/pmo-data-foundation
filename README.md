# PMO data foundation

<a href="https://ferdinandozcc.github.io/pmo-data-foundation/"><img src="docs/hero.png" alt="PMO data foundation: delivery metrics, capacity, Monte Carlo forecasts and a checked AI steering pack" width="100%"></a>

**[▶ Open the live dashboard](https://ferdinandozcc.github.io/pmo-data-foundation/)** (no install, works on a phone)

**In 30 seconds.** Most PMOs report status by hand, so leaders get opinions a week late. This builds the alternative: status computed from the source data, delivery dates given as odds instead of promises, and a steering pack drafted by AI that cannot state a number the data does not contain.

The dashboard has three tabs: **Portfolio** (where delivery stands), **AI in the PMO** (which use cases to pilot first, the bar each must clear to scale, and whether AI is actually making teams faster) and **First 90 days and 12 months** (how I'd stand this up, with targets set against the baseline).

*Synthetic data for a fictional core-insurance software vendor. The method is the point.*

**Companion:** [Product Ops Cockpit](https://ferdinandozcc.github.io/product-ops-cockpit/) ([repo](https://github.com/ferdinandozcc/product-ops-cockpit)), the weekly governance rhythm on top of this data: intake, stage gates with decision rights, a steering forum that tracks decisions to closure, dependencies with customer impact, and the commitments made to each stakeholder. This repo answers *what do the numbers say*; the cockpit answers *what do we decide this week, and who needs to know*.

## Why
Most PMOs report status by hand, so leaders get opinions with a week's delay. This repo shows the alternative: status computed from source data (Jira, Git, CI/CD), with AI used where it saves time and controls where it could mislead.

## What it does

| Piece | File | What it answers |
|---|---|---|
| Portfolio data model | `pmo/model.py`, `docs/data-dictionary.md` | Objectives → initiatives → work → teams, sprints, releases, risks, benefits, with one set of definitions |
| Metrics framework | `pmo/metrics.py`, `docs/metrics-framework.md` | Predictability, flow, quality, investment allocation, capacity, risk, value |
| Strategic alignment | `pmo/metrics.py` | Share of delivered effort traced to each company objective, and how much traces to none |
| Capitalisation | `pmo/metrics.py` | Capex vs opex share of delivered effort, by initiative, under a policy to agree with Finance |
| Capacity model | `pmo/metrics.py` | Actual split by work stream (strategic, support, tech debt, training, unplanned) vs target; demand vs net capacity per team |
| Delivery forecast | `pmo/forecast.py` | P50 and P85 dates and the chance of hitting each target, from each team's own throughput |
| Steering pack | `pmo/steering.py` | A draft for the steering forum; the build fails if it contains a number or date not in the data, or omits an at-risk initiative |
| AI impact | `pmo/metrics.py` | Cycle time and throughput before and after each team adopts an AI practice, with a permutation test so a gain is only claimed when it is unlikely to be noise |
| AI roadmap and plan | `pmo/plan.py` | AI use cases scored on value, feasibility, data readiness and risk, each with a baseline, a scale threshold and a control; first 90 days and 12-month outcomes computed from the baseline |
| Agent-drafted steering packs | `packs/`, `check_packs.py` | A weekly pack drafted by an AI agent on a schedule arrives as a pull request; CI blocks it if it cites a number that isn't in the facts, and a person merges it |
| Dashboard | `pmo/dashboard.py` → `docs/index.html` | One self-contained page with three tabs, rebuilt on every push |

## What the sample portfolio shows
Six initiatives across five teams. Predictability is around two thirds of committed points; strategic work is squeezed by support in the backend teams; demand exceeds capacity everywhere over the next six sprints; two initiatives are off track, one of them because of a cross-team dependency on the data platform. The point isn't the numbers: it's that every one of them is computed, traceable and the same for everyone.

## Run it
```
pip install -r requirements.txt
python -m pytest -q          # data model, metrics, forecast and grounding-check tests
python build.py              # rebuilds data/, docs/index.html and docs/steering-pack.md
PMO_MODE=llm ANTHROPIC_API_KEY=... python build.py   # narrative written by Claude, same check applies
```
CI runs the tests and the build on every push; a steering pack that isn't grounded in the data fails the build.

## A first 90 days, the way I'd run it
The **First 90 days and 12 months** tab has the full plan. In short:
1. **Days 1 to 30, baseline:** tools, data sources, cadences and capacity by team and work stream; today's predictability and work-stream split; the target PMO operating model agreed with Product and Engineering.
2. **Days 31 to 60, one automated dashboard** on a few agreed KPIs, fed from Jira, Git and CI/CD, that retires at least one manual report.
3. **Days 61 to 90, first AI pilot:** generated status summaries with human review, two weeks, and a scale, fix or stop decision against a threshold agreed before it starts.

The AI use cases follow one method: score, baseline, pilot, measure, then scale only what clears the bar. See the **AI in the PMO** tab and `docs/ai-in-the-pmo.md`.
