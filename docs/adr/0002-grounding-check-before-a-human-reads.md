# 2. AI drafts the pack; a check blocks any number not in the data

**Status:** accepted · **Date:** 2026-12-04

## Context
A steering pack is read by people who make funding and staffing decisions. A fluent but wrong number in it is worse than no pack. Language models produce fluent wrong numbers.

## Decision
- Facts are computed in code (`pmo/steering.py: facts`). The model only writes sentences around them.
- `check()` extracts every number and date from the draft and fails if one is not in the facts, if an off-track or at-risk initiative is missing, or if the top RAID item is missing.
- The check runs in three places: in `build.py` (exit 1), in CI on every pack in `packs/`, and as an MCP tool the drafting agent calls on itself before saving.
- The deterministic template narrative is the baseline the AI draft must beat; it also keeps the pipeline working with no API key.

## Consequences
- The model can't round, average or "helpfully" estimate. That is intended.
- The check is lexical: it can't tell that "two" means 2. Numbers in words are a known gap; the prompt asks for digits.
