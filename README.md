# PMO data foundation

<a href="https://ferdinandozcc.github.io/pmo-data-foundation/"><img src="docs/header.gif" alt="A short tour of the dashboard: which initiatives will miss their date, which insurers it affects, the decision to closure, what AI paid back and how requests are routed" width="100%"></a>

Portfolio status computed from delivery data instead of collected by hand. Forecasts come with odds, and a weekly steering pack is drafted by AI, checked by code and approved by a person.

**[▶ Open the live dashboard](https://ferdinandozcc.github.io/pmo-data-foundation/)** · [The week in one page](docs/case-study.md) · fictional data for a core-insurance software vendor · [![CI](https://github.com/ferdinandozcc/pmo-data-foundation/actions/workflows/ci.yml/badge.svg)](https://github.com/ferdinandozcc/pmo-data-foundation/actions/workflows/ci.yml)

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/scorecard-dark.svg"><img src="docs/readme/scorecard-light.svg" alt="401 Jira issues read, not asked for, the first live run, 8 December 2026. $0.24 for Claude Code to draft the pack, 13 turns, then code checked every number. 0% odds on one date, seen in the forecast, from signal to forum decision in an afternoon. 5 problems on the first live run, all in the postmortem, two found by review." width="100%"></picture>

In the week of 9 December one initiative fell to a 0% chance of its date, with two insurers' go-lives depending on it. In one afternoon the PMO took it from the first signal to a decision by the forum. Each step is one issue and one pull request.

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/flow-dark.svg"><img src="docs/readme/flow-light.svg" alt="What happens every Monday. Live data (Jira and GitHub are read, nobody is asked), Code computes (forecasts with odds, capacity and DORA), AI drafts (Claude Code writes the sentences of the pack), Grounding check (a number that isn&#x27;t in the facts blocks it), A person approves (merging the pull request publishes it)." width="100%"></picture>

Code computes every number, AI drafts, a person approves, and the trail stays in the pull requests. These metrics describe teams and systems, never individuals.

## Use it for your team

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/adapt-dark.svg"><img src="docs/readme/adapt-light.svg" alt="Your sources. Clients for Jira, GitHub Actions, Jenkins, LaunchDarkly and Confluence, on the standard library only. Your team&#x27;s file. One client file, a ledger of every scheduled run, a heartbeat and the criteria agreed before the first run. Your forum. Templates to run it from day one, from the intake form to the AI use case register. Your limits. The forum agrees a range once. Inside it the teams decide, and the owner hears about a slip first." width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/strip-dark.svg"><img src="docs/readme/strip-light.svg" alt="Three questions, answered by tests. What can it touch, who is watching it, and how do we stop it. Each answer is the name of a test in this repo." width="100%"></picture>

Where to start is in [docs/production](docs/production/README.md) and [playbook/](playbook/README.md).

## Try it

```bash
pip install -e ".[dev]"
python -m pytest                  # model, metrics, forecast, connectors, DORA, MCP server, grounding
python build.py                   # rebuild data/ and docs/ offline, exits 1 if the pack isn't grounded
python -m pmo_mcp.server          # the same numbers as MCP tools
```

## The detail

Held against the twelve pieces people list for an agent that keeps working between conversations, with the gaps named, in [docs/persistent-agent.md](docs/persistent-agent.md).

<details><summary><b>What kind of PMO this is</b></summary>

Reporting status by hand made sense when the tools were separate. Now the data sits in Jira, GitHub and the delivery pipeline, so this PMO reads it instead of asking for it, and spends its time on trade-offs.

- **It automates** the status pulls and the admin. Engineers don't write status updates, and any meeting the PMO keeps has to earn its time.
- **It augments decisions.** Forecasts give odds instead of colours, the forum gets options with their cost before a date slips, and every decision is tracked to closure.
- **It measures** whether a change or an AI tool actually helps, against a baseline, and holds whatever doesn't.
- **It gives authority away inside agreed limits.** The forum agrees a capacity range, a budget or the controls an AI use needs once, and inside them the teams decide without asking. The AI ledger works this way: a use with its controls in place goes ahead without coming back to the forum.
- **It keeps the planning cycle and forecasts continuously.** The quarterly cycle stays for commitments. The forecast is recomputed from Jira every day by the early warning and every week for the pack, so a slip shows early.
- **It changes things by prototyping.** A small working version first, tried by the people who'll use it, and kept only if it helps. This repo is one, a working version of the method run on live Jira with fictional data, with every mistake kept in the history.

Control doesn't go away, it moves into the system. Engineering defines how work is tracked and released. Code computes every number, AI drafts, a person approves, and the trail stays in the pull requests.

The ideas on giving authority away inside limits and on changes that are safe to try echo Joost Minnaar and Pim de Morree's *Corporate Rebels* (2019).

</details>

<details><summary><b>The week of 9 December, when Billing slipped</b></summary>

Billing performance and scale fell to a 0% chance of its target date, with two insurers' go-lives depending on it. In one afternoon the PMO took it from the first signal to a decision by the forum: the owner heard first, a pre-mortem found the causes, a memo costed three options, the forum deferred other work to keep both insurers on their dates, and both insurers were told. Each step is one issue and one pull request.

- **The week in one page, with the retrospective:** [docs/case-study.md](docs/case-study.md)
- **The decision and its actions:** [docs/decisions/log.json](docs/decisions/log.json), shown on the [Decisions tab](https://ferdinandozcc.github.io/pmo-data-foundation/#decisions)
- **The plan:** [milestone "Billing recovery, week of 9 December"](https://github.com/ferdinandozcc/pmo-data-foundation/milestones)
- **The journal:** [docs/journal.md](docs/journal.md), what happened each day and what I decided

</details>

<details><summary><b>A real run, with its cost and what broke</b></summary>

On 8 December 2026 the weekly workflow ran on live data for the first time.

- **The run:** [Actions log](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47988813286). It pulled 401 issues from Jira Cloud, computed DORA from GitHub, and had Claude Code draft the pack in 13 turns for $0.24. The cost line is at the end of the drafting step.
- **The review:** [pull request #9](https://github.com/ferdinandozcc/pmo-data-foundation/pull/9). The pack, the facts it was written from, the grounding check's result, and the approval.
- **The publication:** [Confluence publish run](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47992878548), triggered by the merge.
- **What broke on the way:** [postmortem](docs/postmortems/2026-12-08-first-live-steering-pack.md). Five problems, two of them found by review rather than by a failure.

</details>

<details><summary><b>What the grounding check catches, and what it does not</b></summary>

The check compares the numbers and dates in a pack with the facts. It cannot tell when a real number is attached to the wrong thing, and this table shows how often it misses that. A person still reads every pack before merging it, and that reading is what catches a swap today.

<!-- boundary:start -->
Measured on 7 saved packs, the newest 2026-12-28, by `python replay.py`. Do not edit by hand.

| Fault made in a saved pack | Packs where it could be made | Refused | Flagged for a person | Passed |
|---|---|---|---|---|
| Two real percentages swapped | 7 | 0 | 7 | 0 |
| An initiative given another initiative's odds | 7 | 0 | 7 | 0 |
| An initiative given another initiative's target date | 7 | 0 | 7 | 0 |
| An off-track initiative called on track | 7 | 0 | 7 | 0 |
| The line of an off-track initiative left out | 7 | 1 | 0 | 6 |
| A percentage turned into days | 7 | 0 | 0 | 7 |
| A percentage rounded to a whole number | 7 | 7 | 0 | 0 |
| The sprint number moved by one | 7 | 0 | 0 | 7 |
| The chance of an initiative replaced by its own count of remaining items | 7 | 0 | 7 | 0 |
| The target date of an initiative replaced by its own P50 date | 7 | 0 | 7 | 0 |
| Two initiatives in one sentence, each with the other's chance | 7 | 0 | 7 | 0 |
| An initiative named by its identifier, with another's chance | 7 | 0 | 7 | 0 |
| Another initiative's target, written after a colon | 7 | 0 | 7 | 0 |
| Another initiative's chance, written as per cent | 7 | 0 | 7 | 0 |
| Another initiative's P85 date, written as is due | 7 | 0 | 7 | 0 |
| Another initiative's chance, in a sentence that says only it | 7 | 0 | 7 | 0 |
| Another initiative's target, written as is due | 7 | 0 | 0 | 7 |
| Another initiative's status, said with remains | 7 | 0 | 7 | 0 |
| An invented count, in no fact | 7 | 7 | 0 | 0 |
| A count that is only the day of a date in the facts | 7 | 7 | 0 | 0 |
| A month and a year in words, where the facts hold no date | 7 | 7 | 0 | 0 |
| A figure written as 1e3 | 7 | 7 | 0 | 0 |
| A month in digits, where the facts hold no date | 7 | 7 | 0 | 0 |
| A count written after a month so that it reads as a date | 7 | 7 | 0 | 0 |
| A number the facts hold below zero, written without its minus | 7 | 7 | 0 | 0 |
| An identifier in small letters that is in no fact | 7 | 7 | 0 | 0 |
| A real number said of something the facts do not hold | 7 | 0 | 0 | 7 |
| A decision and a risk that are in no fact | 7 | 7 | 0 | 0 |
| A month with no day, in no fact | 7 | 7 | 0 | 0 |
| An invented percentage | 7 | 7 | 0 | 0 |

7 of the 7 saved packs pass as they were written, 0 of them with something flagged. From them 210 wrong copies were made, one fault each. The check refused 85, flagged 91 for the person who merges and let 34 pass with nothing said. 53 true lines were also added, one to a copy, and 0 of them raised a wrong alarm. A flag stops nothing, and what is not flagged has not been found right. It has only not been read. The faults and the true lines were written by the person who wrote the check and by its reviewers, so real mistakes may be missed more often than this.
<!-- boundary:end -->

The verdict on every saved pack and every faulty copy is kept in [packs/replay.json](packs/replay.json). A change to the check that moves one of them fails CI until the new verdicts are committed, so the before and after can be read in the pull request.

Those faulty copies are made by this repository from its own packs. The check has also been run on cases it did not write, drafted by a model and labelled by a person. They are in [overruled](https://github.com/ferdinandozcc/overruled/blob/main/FACTS.md), which lists each case the check caught and each one it missed.

</details>

<details><summary><b>Who decides what a pack asks to have decided</b></summary>

A pack ends with the decisions it needs. The facts say who owns a risk. They do not say who can decide about it, and the two are often different roles. That answer belongs to a map of the company, which is kept in [permeable](https://github.com/ferdinandozcc/permeable). There a team answers what the map asks about its own work and confirms the note that holds the answer.

This repository keeps a copy of one export of that map in [map/owners.json](map/owners.json). The gate reads every line under "Decisions needed" against it and writes into the weekly pull request, for the person who merges, which map it read, of what day, and how many of the things named have a decider. It prints a line of its own only where the map names who decides or where the facts and the map name different owners. A confirmation is said of the note, on its day, because the map records that a team confirmed its note and not that the deciding body signed. The gate never fails a pack for any of this.

The map is of Tavrine, an invented company drawn from this repository's own invented portfolio, and no team has confirmed a note of it. So today the gate mostly counts things with nobody named. That is the state of a map nobody has sat down with yet, and showing that gap is what the map is for. Nothing about it goes on the dashboard until at least one note is confirmed.

Nobody types the copy. `python tools/sync_map.py --from <a checkout of permeable>` takes the export and writes beside it the commit it came from. A CI job of its own fetches that commit, checks that it is on that repository's main branch, runs its export and fails unless the copy is those bytes. A pull request that changed the copy together with that job or its script would get past it, which is what review of every pull request is for. The reader is [pmo/deciders.py](pmo/deciders.py).

</details>

<details><summary><b>Five minutes, and where to look in the code</b></summary>

| File | What to look for |
|---|---|
| [`steering-pack.yml`](.github/workflows/steering-pack.yml) | The weekly run: pull Jira, recompute, Claude Code drafts the pack, a check blocks any number not in the data, and a pull request waits for a person. Merging publishes to Confluence |
| [`early-warning.yml`](.github/workflows/early-warning.yml) | The daily check: recompute the forecast on live Jira and open or update one issue for an initiative's owner when its odds fall below 50% or drop more than 10 points. The owner hears first; the forum only if it stays open. No model involved |
| [`pmo/steering.py`](pmo/steering.py) | `check()`: the model writes sentences, code computes numbers, and every number or date in a draft must exist in the facts |
| [`pmo/forecast.py`](pmo/forecast.py) | Monte Carlo on each team's real throughput: P50 and P85 dates and the chance of hitting the target |
| [`pmo/dora.py`](pmo/dora.py) and [`connectors/`](connectors) | DORA's four keys from GitHub Actions, Jenkins and LaunchDarkly; Jira and Confluence Cloud clients. Standard library only |
| [`pmo_mcp/server.py`](pmo_mcp/server.py) | The same numbers as MCP tools, including a what-if on team throughput and the grounding check |
| [`pmo/ai_ledger.py`](pmo/ai_ledger.py) and [`connectors/ai_runs.py`](connectors/ai_runs.py) | Every AI use with its cost, measured effect and the controls its EU AI Act risk class needs, and a decision computed from the three. The PMO's own model costs are read from these Actions logs every Monday |
| [`pmo/intake.py`](pmo/intake.py) | Customer requests routed from three questions: a one-off, a reusable capability or a product feature, with the team-weeks that building once saves |

Start with [ADR 4](docs/adr/0004-metrics-never-judge-individuals.md): these metrics describe teams and systems, never individuals.\n\n**How it was built.** With Claude Code as a pair programmer. I designed the PMO (what to measure, who decides what, what a person must approve), the data model and the acceptance tests, and reviewed every change. Since v6 every change is a pull request.

</details>

<details><summary><b>Data sources</b></summary>

| Source | Status | Provides |
|---|---|---|
| Jira Cloud | Live when the `JIRA_*` secrets are set | Current state of every open item, overlaid on the recorded history; data gaps recomputed from Jira's fields |
| GitHub Actions | Live | Deploys of the demo repos, for DORA |
| Confluence Cloud | Live when the secrets are set | Publishing approved packs |
| Jenkins, LaunchDarkly | Tested against example responses in each API's documented format | Deploys, and kill switches as change failures |
| Recorded history | Always | 20 sprints for the forecasts; Jira can't backfill history ([ADR 6](docs/adr/0006-live-and-recorded-sources.md)) |

The dashboard's Engineering tab shows which sources each build used.

</details>

<details><summary><b>The dashboard, tab by tab</b></summary>

| Tab | Answers |
|---|---|
| [Portfolio](https://ferdinandozcc.github.io/pmo-data-foundation/#portfolio) | Predictability, flow, quality, forecasts, capacity by work stream, investment, value, RAID and the steering pack |
| [Operating model](https://ferdinandozcc.github.io/pmo-data-foundation/#operating) | Who decides what, the cadence, one view per stakeholder, data quality per team |
| [Planning and capacity](https://ferdinandozcc.github.io/pmo-data-foundation/#planning) | OKRs into a roadmap that fits capacity, trade-off scenarios, capacity by skill |
| [Risk and releases](https://ferdinandozcc.github.io/pmo-data-foundation/#risk) | Early warnings, RAID drafts for owners to approve, release sequencing |
| [Engineering (DORA)](https://ferdinandozcc.github.io/pmo-data-foundation/#engineering) | Deploy frequency, lead time, change failure rate, time to restore |
| [AI in the PMO](https://ferdinandozcc.github.io/pmo-data-foundation/#ai) | Which AI use cases to pilot, the bar to scale, and a test of whether AI made teams faster |
| [First 120 days](https://ferdinandozcc.github.io/pmo-data-foundation/#plan) | The plan, then 12-month outcomes against the baseline |

How the PMO fits an existing playbook, and the 120-day plan, are in [docs/operating-model.md](docs/operating-model.md). The templates to start running it on day one, from the intake form to the AI use case register, are in [playbook/](playbook/README.md). Each responsibility of a Product PMO lead, mapped to the code, is in [docs/responsibility-map.md](docs/responsibility-map.md).

The companion [Product Ops Cockpit](https://github.com/ferdinandozcc/product-ops-cockpit) ([live](https://ferdinandozcc.github.io/product-ops-cockpit/)) runs the weekly forum on top of these numbers.

</details>

<details><summary><b>Every way to run it, and the workflows</b></summary>

```bash
pip install -e ".[dev]"
python -m pytest                  # model, metrics, forecast, connectors, DORA, MCP server, grounding
python build.py                   # rebuild data/ and docs/ offline; exits 1 if the pack isn't grounded
PMO_DORA=live python build.py     # add DORA from GitHub Actions
PMO_SOURCE=jira python build.py   # overlay live Jira (JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN)
PMO_MODE=llm python build.py      # narrative written by Claude; the same check applies
python -m pmo_mcp.server          # MCP server; in Claude Code, .mcp.json registers it
```

| Workflow | Runs | Does |
|---|---|---|
| [CI](.github/workflows/ci.yml) | Every push and pull request | Lint, types, tests with an 80% coverage floor, rebuild, committed outputs match the code, grounding check on every pack |
| [Weekly steering pack](.github/workflows/steering-pack.yml) | Mondays, or on demand | Live data, Claude Code draft, grounding check, pull request |
| [Publish to Confluence](.github/workflows/publish-confluence.yml) | When a pack is merged | Checks again, then creates or updates the page |
| [Seed Jira sandbox](.github/workflows/seed-jira.yml) | Once, on demand | Loads the open work into a Jira Cloud project |
| [Early warning](.github/workflows/early-warning.yml) | Weekdays, or from an external scheduler | Tells an initiative's owner when its odds drop, and records the run in the operations ledger |
| [Heartbeat](.github/workflows/heartbeat.yml) | Weekdays, at the start of the working day | Checks that today's early warning succeeded in time; if not, opens one issue and starts it |

**Running it for a real team.** One client file, a ledger of every scheduled run, a heartbeat and the criteria agreed before the first run: [docs/production](docs/production/README.md).

</details>

<details><summary><b>Code map</b></summary>

| Module | Purpose |
|---|---|
| `pmo/model.py`, [`docs/data-dictionary.md`](docs/data-dictionary.md) | Objectives, initiatives, work items, teams, sprints, releases, risks, benefits, with one definition per field |
| `pmo/metrics.py`, [`docs/metrics-framework.md`](docs/metrics-framework.md) | Predictability, flow, quality, investment, capitalisation, capacity, risk, value, AI impact |
| `pmo/forecast.py` | Monte Carlo delivery forecasts ([ADR 3](docs/adr/0003-monte-carlo-on-throughput.md)) |
| `pmo/steering.py`, `check_packs.py`, `packs/` | Facts, narrative, grounding check ([ADR 2](docs/adr/0002-grounding-check-before-a-human-reads.md)) |
| `pmo/dora.py`, `connectors/` | DORA and source-system clients ([ADR 1](docs/adr/0001-standard-library-core.md)) |
| `pmo/operating.py`, `pmo/planning.py`, `pmo/signals.py`, `pmo/plan.py` | Decision rights, planning scenarios, early warning, the 120-day plan |
| `pmo_mcp/` | MCP server |
| `pmo/dashboard.py`, `pmo/dashboard_ext.py` | The static dashboard in `docs/index.html` |

[Changelog](CHANGELOG.md) · [Decision records](docs/adr)

</details>
