# CLAUDE.md

Only what isn't obvious from the code.

- `pmo/` and `connectors/` are standard library only (docs/adr/0001). Optional deps go in pyproject extras.
- Numbers in any narrative come from `pmo.steering.facts`. Never let a model compute or round them; `check()` must pass.
- No metric per person, no assignee field (docs/adr/0004).
- Committed `data/` and `docs/` come from the weekly live run (Jira and GitHub). CI rebuilds offline in a scratch copy to prove the build and the grounding check still pass.
- Done means `ruff check .`, `mypy`, `pytest` and `python check_packs.py` pass.
