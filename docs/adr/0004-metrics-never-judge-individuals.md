# 4. Metrics describe teams and systems, never individuals

**Status:** accepted · **Date:** 2026-12-08

## Context
Engineering metrics turned into individual targets get gamed and destroy the trust that makes the data honest (Goodhart). Engineers who suspect a PMO is building a performance dashboard stop updating Jira accurately, and every metric downstream rots.

## Decision
- No metric in this repo is computed per person. The data model has teams, not assignees.
- DORA and flow metrics are for conversations about the system: where work waits, what breaks, what to fix. They are never targets in a performance review.
- People assignment stays with Engineering Managers (`pmo/operating.py`, decision rights; tested in `tests/test_v5.py`, which covers the v5 operating model).
- Data quality is published to the Engineering Managers first, before any metric reaches leadership.

## Consequences
- Some questions ("who is overloaded?") have to go through the EM. That is the point.
- If a future change adds an assignee field, this ADR has to be superseded explicitly.
