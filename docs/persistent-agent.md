# The twelve pieces of a persistent agent, and where each one is here

An agent that keeps working between conversations needs more than a prompt. A list of twelve pieces has been going
round, and this page holds this repository against it. Each row names the file or test that does the job. Where a
piece is missing or only half there, the row says so.

The agent in question is the weekly steering pack and the daily early warning. Everything runs on a demo Jira with
fictional data.

| # | Piece | State | Where it is, or what is missing |
|---|---|---|---|
| 1 | Goal | Have | The pack's brief in [`packs/AGENT_PROMPT.md`](../packs/AGENT_PROMPT.md), and the success and stop criteria agreed before the first run in [`clients/example.toml`](../clients/example.toml) |
| 2 | Memory | Have | Every pack is kept with the facts it was written from (`packs/<date>.md`, `packs/<date>.facts.json`). The decision log ([`pmo/decisions.py`](../pmo/decisions.py)) carries what the forum already decided into the next pack |
| 3 | Human feedback | Partly | A person approves each pack by merging it ([ADR 0005](adr/0005-human-approval-is-a-merge.md)), and a logged decision changes the next pack. A reviewer's comments on a pack change nothing later. That loop is missing |
| 4 | Triggers | Have | Three schedules ([steering pack](../.github/workflows/steering-pack.yml), [early warning](../.github/workflows/early-warning.yml), [heartbeat](../.github/workflows/heartbeat.yml)), a call from an outside scheduler, and two started by a person ([a question](../.github/workflows/ask-the-portfolio.yml), [a decision memo](../.github/workflows/decision-memo.yml)) |
| 5 | Heartbeat | Have | [`operate/heartbeat.py`](../operate/heartbeat.py) checks each morning that the early warning ran in time, opens an issue and restarts it if not. Drilled on 20 Dec 2026 |
| 6 | Durable runs | Missing | A run that fails starts again from the beginning. Steps are not saved one by one, because a run is short and rebuilds everything from the source |
| 7 | Traces | Have | One line per scheduled run in the operations ledger ([`operate/ledger.py`](../operate/ledger.py)), the real cost of each model run ([`connectors/ai_runs.py`](../connectors/ai_runs.py)), and the build and check logs in each pack's pull request |
| 8 | Evals on every run | Have | Every pack passes the grounding check before a person sees it ([`check_packs.py`](../check_packs.py)). A number that is not in the computed facts blocks the pull request |
| 9 | Improvements | Partly | Written postmortems ([`docs/postmortems/`](postmortems/)), and a look-back in every pack's pull request that compares its forecast with the last one and with what happened ([`pmo/lookback.py`](../pmo/lookback.py)). The look-back reports. It does not change the agent by itself, and a person decides what to do with it |
| 10 | Identity | Partly | The approver is named in the client file and in `CODEOWNERS`, and each outside system has its own secret. The agent has no keys of its own. It runs with the repository's |
| 11 | Limits | Partly | A time limit on every job, a cap of 25 turns for the drafting model, and a fixed list of what it may use (read a file, write a file, and three checks from the PMO's own server). There is no cap in money. The weekly run has cost about 30 cents |
| 12 | Kill switch | Have | One repository variable, `PMO_PAUSED`, stops every job the agent runs in, whatever started it. Steps and drill in [production/README.md](production/README.md#pausing-it) |

What the look-back found the first time it ran is worth saying here. Every pack since 8 December 2026 carries the same
forecast, row for row, because nobody moves the demo board between runs. So there is no outcome yet to check a
forecast against, and no hit rate is shown until there is one.
