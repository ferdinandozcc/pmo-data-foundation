# CLAUDE.md

Only what isn't obvious from the code. Each rule ends with the code or test that enforces it, and
`tests/test_house_rules.py` fails if one of those references disappears.

- `pmo/` and `connectors/` are standard library only (docs/adr/0001). Optional deps go in pyproject extras. `docs/adr/0001-standard-library-core.md` `tests/test_house_rules.py::test_the_core_imports_only_the_standard_library`
- Numbers in any narrative come from `pmo.steering.facts`. Never let a model compute or round them; `check()` must pass. `pmo/steering.py::check` `tests/test_pmo.py::test_check_catches_invented_number` `tests/test_pmo.py::test_check_packs_rejects_invented_numbers`
- No metric per person, no assignee field (docs/adr/0004). `docs/adr/0004-metrics-never-judge-individuals.md` `operate/client.py::FORBIDDEN` `tests/test_operate.py::test_a_per_person_field_is_refused` `tests/test_house_rules.py::test_no_data_file_names_a_person_field`
- Committed `data/` and `docs/` come from the weekly live run (Jira and GitHub). CI rebuilds offline in a scratch copy to prove the build and the grounding check still pass. A coding agent doesn't edit `data/` or the facts a pack was written from. `.github/workflows/ci.yml` `tools/guard.py::PROTECTED` `tools/guard.py::PROTECTED_ENDINGS`
- A person approves. Merging a pack's pull request is the approval that publishes it (docs/adr/0005), so a coding agent never approves or merges one, never writes the operations ledger by hand and never starts a workflow. `docs/adr/0005-human-approval-is-a-merge.md` `tools/guard.py::check` `tools/ledger_record.sh`
- What the grounding check catches is measured on every saved pack and kept in `packs/replay.json`. A change to the check that moves a verdict commits the new file, and nobody types a verdict into it. `tests/test_replay.py::test_a_check_that_changes_its_mind_fails_until_the_new_verdicts_are_committed` `tests/test_replay.py::test_a_table_typed_by_hand_fails`

Done means `ruff check .`, `mypy`, `pytest`, `python check_packs.py --require-snapshots` and `python replay.py --check` pass. `.github/workflows/ci.yml`

`tools/guard.py` is wired as a Claude Code hook (`.claude/settings.json`). It refuses the commands and edits above
before they run, and lets the weekly job draft `packs/<date>.md`. It is a seatbelt, not a security boundary.
