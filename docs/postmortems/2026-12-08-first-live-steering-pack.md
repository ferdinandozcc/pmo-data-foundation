# Postmortem: the first live run of the weekly steering pack

**Date:** 8 December 2026 · **Status:** resolved · **Format:** blameless

## Summary

The weekly steering pack ran on live data for the first time. Jira Cloud supplied 401 issues, GitHub Actions supplied the deploys, and Claude Code drafted the pack. It took four workflow runs and six pull requests, over about an hour, to get a pack that was drafted, checked, approved and published to Confluence.

Nothing wrong was ever published. The grounding check passed on every pack that reached review, and nothing reached Confluence until a person merged it. But two of the problems we found meant the safety net was weaker than we believed. The gate could not stop a failing pack, and CI could not have run on a live pack at all.

## Impact

- No incorrect figure reached a reader. Confluence received one pack, after review.
- The first successful run was delayed by about 25 minutes by configuration errors.
- Merging the pack was delayed by about 45 minutes by the problems below.
- Model cost for the whole incident was under one dollar, across two drafting runs ($0.29 and $0.24).

## Timeline (UTC)

| Time | Event |
|---|---|
| 04:05 | Run 1 [fails](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47983871497) before drafting. The Claude Code action needs `id-token: write` to authenticate. Fixed in [#7](https://github.com/ferdinandozcc/pmo-data-foundation/pull/7) |
| 04:15 | Run 2 [fails](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47985095445). The draft needed 14 turns and the limit was 12. Raised to 25 in [#8](https://github.com/ferdinandozcc/pmo-data-foundation/pull/8) |
| 04:28 | Run 3 [succeeds](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47986774459). The new pack passes the grounding check and pull request [#9](https://github.com/ferdinandozcc/pmo-data-foundation/pull/9) opens. Reading the log shows the November example pack failed the same check |
| 04:38 | [#10](https://github.com/ferdinandozcc/pmo-data-foundation/pull/10) merged. It fixes problems 1 to 3 below and the DORA display |
| 04:44 | Run 4 [succeeds](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47988813286) and updates #9 with a facts snapshot |
| 04:46 | CI on #9 [hits its 10-minute timeout](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47989146317) |
| 05:12 | [#11](https://github.com/ferdinandozcc/pmo-data-foundation/pull/11) merged. It fixes problems 4 and 5 |
| 05:13 | CI on #9 passes |
| 05:15 | #9 reviewed and merged. The pack is [published to Confluence](https://github.com/ferdinandozcc/pmo-data-foundation/actions/runs/47992878548) |

## What went wrong, and why

**1. Old packs were checked against today's data.** `check_packs.py` compared every pack in `packs/` with the current `data/facts.json`. Once live Jira changed the numbers, the correct November pack failed. The check assumed facts never change. *Fix:* every pack is saved with a snapshot of the facts it was written from, `packs/<date>.facts.json`, and is checked against that snapshot.

**2. The gate could not block.** The gate step piped its output into `tee` to keep a log. Without `pipefail`, the step's exit code was `tee`'s, which always succeeds. A failing pack would still have opened a pull request. It didn't happen, because the new pack passed. *Fix:* `set -o pipefail` on both piped steps.

**3. CI's determinism check could not hold on live data.** CI rebuilt the outputs offline and failed if they differed from the committed ones. That was right while all data was recorded. Once the committed data came from live Jira, every live pack would have turned `main` red. *Fix:* CI now rebuilds in a scratch copy, so it still proves the build and the grounding check work, without comparing against live data.

**4. Two tests read committed files that had become live data.** The MCP test checked the committed steering pack against offline facts, and a pack test used `data/facts.json`. Both had assumed those files were the recorded sample. *Fix:* both tests use offline facts or the pack's own snapshot.

**5. A forecast scenario could run for thousands of sprints.** The planning scenario "defer release automation" was modelled as throughput × 0.0001 instead of zero. Each of 5,000 Monte Carlo runs then looped until the remaining work reached zero. The full test suite took about two minutes locally and timed out in CI. *Fix:* deferred work is skipped, and a team with no throughput history is never forecast, so the loop always ends. The suite now runs in about five seconds.

**Display issue.** DORA lead time was rounded to one decimal of an hour and showed "0.0 h", because the demo repos deploy in about a minute. It now keeps two decimals and shows minutes under an hour, with a note explaining why.

## What caught each problem

| Problem | Caught by |
|---|---|
| 1. Old packs vs new data | Reading the gate's log on the first successful run, not the gate's result |
| 2. Gate could not block | Reviewing the workflow after problem 1, asking whether a failure would actually have stopped the PR |
| 3. CI on live data | Reasoning about what would happen after merging #9, before merging it |
| 4 and 5. Tests and timeout | CI on the live pack branch |

Problems 2 and 3 were found by review, not by a failure. That is the lesson worth keeping.

## Lessons

- **Test the safety net itself.** A gate that has never failed in anger is not yet a gate. Each control now has a test that makes it fail on purpose.
- **Recorded and live data have different contracts.** Anything that compares outputs must say which data it expects. [ADR 6](../adr/0006-live-and-recorded-sources.md) records the split.
- **Pilot on real data before trusting the design.** Every one of these problems was invisible on recorded data.

## Follow-ups

| Action | Status |
|---|---|
| Facts snapshot per pack, and a test that an old pack passes against its own snapshot | Done, #10 |
| `pipefail` on every piped step in workflows | Done, #10 |
| Deferred work skipped in forecasts, with a test | Done, #11 |
| The agent's MCP self-check also read recorded data while drafting from live data. The final gate used live data, so nothing wrong was published. The MCP server now reads live Jira when the workflow does | In review, [#12](https://github.com/ferdinandozcc/pmo-data-foundation/pull/12) |
| Confirm the `create-pull-request` v8 upgrade on a scheduled run before merging it | Open |
