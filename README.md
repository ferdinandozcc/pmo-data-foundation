# PMO data foundation

<a href="https://ferdinandozcc.github.io/pmo-data-foundation/"><img src="docs/hero.png" alt="PMO data foundation: delivery metrics, capacity, Monte Carlo forecasts and a checked AI steering pack" width="100%"></a>

**[▶ Open the live dashboard](https://ferdinandozcc.github.io/pmo-data-foundation/)** (no install, works on a phone)

**In 30 seconds.** Most PMOs report status by hand, so leaders get opinions a week late. This builds the alternative: status computed from the source data, delivery dates given as odds instead of promises, and a steering pack drafted by AI that cannot state a number the data does not contain.

The dashboard has six tabs, each with its own link:

| Tab | Answers | Link |
|---|---|---|
| **Portfolio** | Where delivery stands: predictability, flow, quality, forecasts, capacity, investment, value, RAID, steering pack | [#portfolio](https://ferdinandozcc.github.io/pmo-data-foundation/#portfolio) |
| **Operating model** | Who decides what in a matrix, the cadence on top of an existing Kanban playbook, one view per stakeholder, where every field comes from, data quality per team | [#operating](https://ferdinandozcc.github.io/pmo-data-foundation/#operating) |
| **Planning and capacity** | Objectives and OKRs into a capacity-aligned roadmap, trade-off scenarios for the forum, capacity by skill | [#planning](https://ferdinandozcc.github.io/pmo-data-foundation/#planning) |
| **Risk and releases** | Early warning on schedule and dependency risk, RAID drafts for owners to approve, release plan with sequencing and communication | [#risk](https://ferdinandozcc.github.io/pmo-data-foundation/#risk) |
| **AI in the PMO** | Which use cases to pilot, the bar to scale, and whether AI is really making teams faster | [#ai](https://ferdinandozcc.github.io/pmo-data-foundation/#ai) |
| **First 120 days and 12 months** | 30, 60, 90, 120 days, then outcomes against the baseline | [#plan](https://ferdinandozcc.github.io/pmo-data-foundation/#plan) |

*Synthetic data for a fictional core-insurance software vendor. The method is the point.*

**Companion:** [Product Ops Cockpit](https://ferdinandozcc.github.io/product-ops-cockpit/) ([repo](https://github.com/ferdinandozcc/product-ops-cockpit)), the weekly governance rhythm on top of this data: intake, stage gates with decision rights, a steering forum that tracks decisions to closure, dependencies with customer impact, and the commitments made to each stakeholder. This repo answers *what do the numbers say*; the cockpit answers *what do we decide this week, and who needs to know*.

## Designed for a matrix that already has its own playbook
Many product organisations already run a Kanban-inspired playbook with continuous planning and two-week sprints, in a matrix of development teams, engineering leadership, lead developers and product ownership. A PMO that adds ceremonies there fails. This one adds **no ceremony at team level**: it reads the data the existing rhythms produce, and runs three forums above them (portfolio review, release planning, quarterly planning).

The first thing it settles is **who decides what** (`pmo/operating.py`): the forum decides allocation, Engineering Managers own the assignment of people, the CPTO decides the quarterly plan, the Director of Engineering decides release go/no-go, and the PMO proposes, runs and records. Each key relationship gets its own view:

| Relationship | What they need from the PMO |
|---|---|
| CPTO | Progress, risk and investment on one page, with the decisions needed |
| Director, Product & Strategy | Whether the roadmap still fits capacity, and the trade-offs ready for the forum |
| Director of Engineering | Flow, predictability, quality, release slips and skill constraints |
| Engineering Managers | Their team's capacity, work-stream split, data quality and planning inputs |
| Finance | Capitalisation and investment split, on clean effort data |
| Information security and AI governance | How AI in the PMO is controlled |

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
| Operating model | `pmo/operating.py` | Decision rights by role, the cadence on top of an existing playbook, source-system mapping, data quality per team, one view per stakeholder |
| Planning and capacity | `pmo/planning.py` | Objectives and OKRs into a roadmap at 85% confidence; trade-off scenarios rerun through the same Monte Carlo; demand vs capacity by skill; release plan with dependency sequencing |
| Early warning and RAID drafts | `pmo/signals.py` | Rules on forecast odds, ageing work, falling throughput and late dependencies, explained in one line each; RAID drafts that update existing entries and wait for the owner |
| Dashboard | `pmo/dashboard.py`, `pmo/dashboard_ext.py` → `docs/index.html` | One self-contained page with six tabs, rebuilt on every push |

## What the sample portfolio shows
Six initiatives across five teams. Predictability is around two thirds of committed points; strategic work is squeezed by support in the backend teams; demand exceeds capacity everywhere over the next six sprints; two initiatives are off track, one of them because of a cross-team dependency on the data platform. The point isn't the numbers: it's that every one of them is computed, traceable and the same for everyone.

## Run it
```
pip install -r requirements.txt
python -m pytest -q          # data model, metrics, forecast, operating model, early warning and grounding-check tests
python build.py              # rebuilds data/, docs/index.html and docs/steering-pack.md
PMO_MODE=llm ANTHROPIC_API_KEY=... python build.py   # narrative written by Claude, same check applies
```
CI runs the tests and the build on every push; a steering pack that isn't grounded in the data fails the build.

## The first 120 days, the way I'd run it
The **First 120 days and 12 months** tab has the full plan. In short:
1. **Days 1 to 30, listen and baseline:** one-to-ones with the CPTO, the Director of Product & Strategy, the Director of Engineering and every EM; map sources and cadences; measure predictability, flow and the work-stream split; data quality per team; agree decision rights.
2. **Days 31 to 60, one source of truth:** the first automated dashboard from Jira, Git and CI/CD, retiring one manual report; intake, prioritisation and stage gates; capacity by team and work stream agreed with the EMs; the portfolio review starts.
3. **Days 61 to 90, AI with control:** the first AI pilot with human review; early-warning rules on; the release plan for the next core platform release; scale, fix or stop against a threshold agreed up front.
4. **Days 91 to 120, the first planning cycle on the new foundation:** quarterly planning on measured capacity, trade-off scenarios to the forum, the skill dimension added with the EMs, and 12-month targets proposed against the baseline.

The AI use cases follow one method: score, baseline, pilot, measure, then scale only what clears the bar. See the **AI in the PMO** tab and `docs/ai-in-the-pmo.md`.

## Traceability: every responsibility in a typical Product PMO Lead role, and where it lives

| Responsibility | Where | File |
|---|---|---|
| Portfolio data model and definitions: initiatives, work, teams, capacity, releases, risks, benefits and their links | Portfolio · Operating model | `pmo/model.py`, `docs/data-dictionary.md` |
| Automated dashboards from source systems, data quality and common definitions | Operating model (sources, data quality) | `pmo/operating.py`, `pmo/dashboard.py` |
| Lightweight governance: intake, prioritisation, stages, decision rights | Operating model (decision rights) | `pmo/operating.py` |
| Quarterly and annual planning: objectives and OKRs into a capacity-aligned roadmap | Planning and capacity | `pmo/planning.py` |
| Portfolio reviews and steering forums, decisions tracked to closure | Portfolio (steering pack) · Operating model (cadence) | `pmo/steering.py` |
| Metrics framework: alignment, predictability, flow, quality, investment, capacity, value | Portfolio | `pmo/metrics.py`, `docs/metrics-framework.md` |
| Trends, bottlenecks, capacity constraints; expectations on dates, scope and capacity | Portfolio · Planning and capacity | `pmo/forecast.py`, `pmo/planning.py` |
| Capacity model: demand vs net capacity by team, **skill** and work stream | Portfolio · Planning and capacity | `pmo/metrics.py`, `pmo/planning.py` |
| Allocation proposals and trade-off scenarios; the forum decides, EMs assign people | Planning and capacity · Operating model | `pmo/planning.py`, `pmo/operating.py` |
| Roadmap for AI in the PMO: use cases, pilots, measured impact, scale what works | AI in the PMO | `pmo/plan.py`, `pmo/metrics.py` |
| AI to forecast dates and capacity, predict schedule and dependency risk, early warning | Portfolio (forecast) · Risk and releases | `pmo/forecast.py`, `pmo/signals.py` |
| Generative AI for status summaries, steering packs and RAID updates, with human review | Portfolio · Risk and releases | `pmo/steering.py`, `pmo/signals.py`, `packs/` |
| Responsible AI: security, GDPR, AI governance | Operating model (view for information security) · AI in the PMO | `pmo/operating.py`, `docs/ai-in-the-pmo.md` |
| Portfolio RAID with owners and data-backed escalation | Portfolio · Risk and releases | `pmo/metrics.py`, `pmo/signals.py` |
| Cross-team dependencies and releases planned, sequenced and communicated | Risk and releases | `pmo/planning.py` |
| Fit-for-purpose practices and data and AI literacy | Operating model (cadence) · First 120 days | `pmo/operating.py`, `pmo/plan.py` |
| Financial portfolio management: investment allocation and capitalisation | Portfolio | `pmo/metrics.py` |
