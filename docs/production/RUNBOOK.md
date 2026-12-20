# Runbook

For the person on duty for a client's PMO run.

## Statuses

| What you see | What it means | What to do | By when |
|---|---|---|---|
| Ledger line `success`, before `day_starts` | The service worked | Nothing | |
| Ledger line `success`, after `day_starts` | The job worked, the service didn't: the warning arrived late | Note it. Twice in a week, move the trigger to the external scheduler below | Same week |
| Ledger line `failure` | The job broke. The run URL in the line has the logs | Read the log. A Jira credential or permission error goes to the client's Jira admin. Anything else, fix and rerun by hand | Same day |
| A `heartbeat` issue | The job had not succeeded by the start of the working day. The heartbeat has started it | Check that the restarted run succeeded, then comment on the issue with the cause | Within the hour |
| Two missed days in a row | A stop criterion | Pause the run and tell the client sponsor | Same day |
| A pack rejected by the approver | The approver didn't trust it | Ask why, log the reason in the pack's pull request, and fix the cause before the next pack | Before the next pack |
| A number refused by the grounding check | The draft quoted a figure the data doesn't have. Nothing was published | Nothing to undo. Look at which number, and whether the prompt or the data needs fixing | Before the next pack |

## Taking the schedule off GitHub's timing

GitHub's scheduler can start a job hours late. For a real client, an external scheduler starts the jobs instead, and
the GitHub schedule stays as a fallback.

1. Create a fine-grained token for this repository with **Contents: read and write** only (GitHub requires it for repository_dispatch). If you prefer, call workflow_dispatch instead, which needs **Actions: read and write**.
2. In the external scheduler, make a weekday call at 05:47 UTC:

```
POST https://api.github.com/repos/<owner>/<repo>/dispatches
Authorization: Bearer <token>
{"event_type": "early-warning"}
```

3. Make a second call at the client's `day_starts` with `{"event_type": "heartbeat"}`.
4. Watch the ledger for a week. The scheduler delay should drop to minutes.

## Rules that don't change under pressure

- Nothing is published to a client's leadership without the approver's merge.
- A threshold or a criterion changes only with the sponsor's agreement, written in the client file's history.
- A metric never describes a person.
- Bad data is reported to the client with the issues it came from, and fixed in their Jira, never in ours.
