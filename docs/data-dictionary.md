# Data dictionary

One set of definitions for every team. If two dashboards disagree, this file decides.

| Entity | Key fields | Source system | Definition |
|---|---|---|---|
| Objective | id, title, key_result | Strategy / OKR tool | What the portfolio is for this year. Every initiative links to one. |
| Initiative | id, objective_id, investment, stage, target_date, owner | Portfolio tool or Jira (epic of epics) | A portfolio item that needs a decision. Investment is **grow**, **run** or **transform**. |
| Item | key, team_id, initiative_id, work_stream, points, sprint, created, started, done, release | Jira | A unit of work. `sprint` is the sprint it was **committed** to, not where it ended. |
| Work stream | strategic, support, tech_debt, training, unplanned | Jira label / component | Where capacity goes. Compared against the agreed target split. |
| Team | id, skill, people, points_per_person_sprint | HR / Engineering Managers | Net capacity = people × points per person per sprint, after leave and ceremonies. |
| Sprint | number, start, end | Jira | Two-week cadence. |
| Release | id | Git tags / CI/CD | The release an item shipped in. |
| RAID item | kind, initiative_id, owner, probability, impact, raised, closed, depends_on | RAID log | Risk, assumption, issue or dependency. Score = probability × impact (1 to 25). |
| Benefit | initiative_id, metric, baseline, target, actual | Product analytics / finance | The value an initiative promised, measured after release. |

## Rules
- **Done** means released, not merged.
- **Planned vs delivered** counts points committed to a sprint and finished by that sprint's end. Spillover counts against the sprint it was committed to.
- **Lead time** = created → done. **Cycle time** = started → done.
- An item without a work stream is a data-quality defect, reported, not guessed.
