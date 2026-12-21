# Running it for a real team

Everything in this repository runs on a demo Jira. This folder is what changes when it runs for a real team: one
client file, a ledger of every scheduled run, a heartbeat that checks the job ran in time for the working day, and the
criteria agreed before the first run.

| Piece | Where | What it answers |
|---|---|---|
| Client file | [`clients/example.toml`](../../clients/example.toml) | Which Jira projects, who approves, when the day starts, and the success and stop criteria. No secrets and no per-person fields, and the loader refuses both |
| Operations ledger | [`operate/ledger.py`](../../operate/ledger.py), branch `ops-ledger` | Did every job run, how late was the scheduler, what failed, what it cost. One line per run, on its own branch so `main` stays clean |
| Heartbeat | [`operate/heartbeat.py`](../../operate/heartbeat.py), [`heartbeat.yml`](../../.github/workflows/heartbeat.yml) | Had today's early warning succeeded by the start of the working day? If not, one issue and a restart |
| Pause | repository variable `PMO_PAUSED` | Can one person stop every job at once, and see that it stopped |
| Onboarding | [ONBOARDING.md](ONBOARDING.md) | The data agreement, the read-only account, what is read and what never is |
| Runbook | [RUNBOOK.md](RUNBOOK.md) | What to do for each status, and how to take scheduling off GitHub's timing |

```
python -m operate.ledger summary --file ledger/runs.jsonl --client example     # four weeks of one job
python -m operate.heartbeat --file ledger/runs.jsonl --client example --dry-run
python -m pytest -q tests/test_operate.py
```

## Why the heartbeat exists

The early warning was scheduled for 05:47 UTC on weekdays, before the working day in Madrid. In December 2026 GitHub
started it between about 6 and 20 hours late. Every run was green, and the warning still arrived after the morning it
was meant for. A job that succeeds too late is a failed service, so timeliness is measured separately from success,
and the heartbeat checks it every morning.

## The four weeks of shadow mode

| Week | What happens | Who |
|---|---|---|
| 0 | Data agreement signed, read-only service account, client file written, success and stop criteria agreed | Client sponsor, data protection contact, PMO |
| 1 | Daily early warning and weekly pack run on the client's Jira. Issues and packs go to the PMO only, not to the teams | PMO |
| 2 to 4 | The approver reviews each pack and merges or rejects it. Warnings go to the initiative owners. Every decision a warning or pack changed is logged in `docs/decisions` | Approver, initiative owners |
| End of 4 | `python -m operate.ledger summary` against the success criteria. Continue, change or stop, decided by the client sponsor | Client sponsor |

Any stop criterion pauses the run until the cause is fixed and the client agrees to restart.

## Pausing it

One flag stops the agent. With the repository variable `PMO_PAUSED` set to `true`, the steering pack, the early
warning, the heartbeat, the decision memo and the question workflow do nothing, whether a schedule, a person or the
heartbeat's restart started them. Each run then shows one job called `paused` that says why. Publishing a pack that a
person has already merged is not paused, because that was a person's decision.

The heartbeat is paused too, on purpose. Otherwise it would see that the early warning did not run and start it again.

**Drill, about two minutes, no model call and no cost.**
1. In the repository, Settings, Secrets and variables, Actions, Variables, add `PMO_PAUSED` with the value `true`.
2. In Actions, open "Early warning" and press "Run workflow".
3. The run finishes in seconds. It has a green job `paused` with the notice, and the job `check` is skipped. No issue
   is opened and no line is added to the ledger.
4. Delete the variable. Run "Early warning" once more and see `check` run as usual.

A coding agent does not set the variable or start the run. The repository's hook refuses both.

## What it measures from day one

- **Reliability.** Completion rate and on-time rate per job, failures, scheduler delay.
- **Control.** Packs approved, rejected and the days to approval. Grounding failures caught before a reader, and the target of zero published.
- **Value.** Decisions a warning or a pack changed, and the hours the team used to spend on the status report, measured in week 0 and again in week 4.
- **Cost.** Model cost per pack and per month.

Metrics describe the portfolio and the service, never a person ([ADR 0004](../adr/0004-metrics-never-judge-individuals.md)).
