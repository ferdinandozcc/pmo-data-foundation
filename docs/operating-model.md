# Operating model

How the PMO fits an organisation that already has its own delivery playbook. The code is `pmo/operating.py`; the live view is the [Operating model tab](https://ferdinandozcc.github.io/pmo-data-foundation/#operating).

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


## The first 120 days
The **First 120 days and 12 months** tab has the full plan. In short:
1. **Days 1 to 30, listen and baseline:** one-to-ones with the CPTO, the Director of Product & Strategy, the Director of Engineering and every EM; map sources and cadences; measure predictability, flow and the work-stream split; data quality per team; agree decision rights.
2. **Days 31 to 60, one source of truth:** the first automated dashboard from Jira, Git and CI/CD, retiring one manual report; intake, prioritisation and stage gates; capacity by team and work stream agreed with the EMs; the portfolio review starts.
3. **Days 61 to 90, AI with control:** the first AI pilot with human review; early-warning rules on; the release plan for the next core platform release; scale, fix or stop against a threshold agreed up front.
4. **Days 91 to 120, the first planning cycle on the new foundation:** quarterly planning on measured capacity, trade-off scenarios to the forum, the skill dimension added with the EMs, and 12-month targets proposed against the baseline.

The AI use cases follow one method: score, baseline, pilot, measure, then scale only what clears the bar. See the **AI in the PMO** tab and `docs/ai-in-the-pmo.md`.


## What the sample portfolio shows
Six initiatives across five teams. Predictability is around two thirds of committed points; strategic work is squeezed by support in the backend teams; demand exceeds capacity everywhere over the next six sprints; two initiatives are off track, one of them because of a cross-team dependency on the data platform. The point isn't the numbers: it's that every one of them is computed, traceable and the same for everyone.

