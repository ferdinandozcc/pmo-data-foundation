# CLAUDE.md

Only what isn't obvious from the code. Each rule ends with the code or test that enforces it, and
`tests/test_house_rules.py` fails if one of those references disappears.

- `pmo/` and `connectors/` are standard library only (docs/adr/0001). Optional deps go in pyproject extras. `docs/adr/0001-standard-library-core.md` `tests/test_house_rules.py::test_the_core_imports_only_the_standard_library`
- Numbers in any narrative come from `pmo.steering.facts`. Never let a model compute or round them; `check()` must pass. `pmo/steering.py::check` `tests/test_pmo.py::test_check_catches_invented_number` `tests/test_pmo.py::test_check_packs_rejects_invented_numbers`
- No metric per person, no assignee field (docs/adr/0004). `docs/adr/0004-metrics-never-judge-individuals.md` `operate/client.py::FORBIDDEN` `tests/test_operate.py::test_a_per_person_field_is_refused` `tests/test_house_rules.py::test_no_data_file_names_a_person_field`
- Committed `data/` comes from the weekly live run (Jira and GitHub). A coding agent doesn't edit it or the facts a pack was written from, and runs `build.py` only in a copy under /tmp. `docs/index.html` is written by `python render.py` from the committed files, never typed, and CI checks it is current. `.github/workflows/ci.yml` `tools/guard.py::PROTECTED` `tools/guard.py::PROTECTED_ENDINGS` `tools/guard.py::BUILD` `tests/test_render.py::test_the_committed_page_is_what_the_code_renders_from_the_committed_files` `tests/test_render.py::test_a_page_typed_by_hand_fails_the_check`
- A person approves. Merging a pack's pull request is the approval that publishes it (docs/adr/0005), so a coding agent never approves or merges one, never writes the operations ledger by hand and never starts a workflow. `docs/adr/0005-human-approval-is-a-merge.md` `tools/guard.py::check` `tools/ledger_record.sh`
- What the grounding check catches is measured on every saved pack and kept in `packs/replay.json`. A change to the check that moves a verdict commits the new file, and nobody types a verdict into it. `tests/test_replay.py::test_a_check_that_changes_its_mind_fails_until_the_new_verdicts_are_committed` `tests/test_replay.py::test_a_table_typed_by_hand_fails`
- `map/` is a copy of one export of one commit on the main branch of permeable. Nobody types it. `python tools/sync_map.py --from <a checkout of permeable>` takes it, and CI fails unless that commit exports those bytes. `tools/sync_map.py::prove` `tests/test_sync_map.py::test_a_copy_and_a_record_written_together_by_hand_pass_the_check_and_fail_the_proof` `tests/test_sync_map.py::test_a_commit_that_is_not_on_main_proves_nothing_however_well_it_exports_the_copy`

Done means `ruff check .`, `mypy`, `pytest`, `python check_packs.py --require-snapshots`, `python replay.py --check` and `python render.py --check` pass. `.github/workflows/ci.yml`

`tools/guard.py` is wired as a Claude Code hook (`.claude/settings.json`). It refuses the commands and edits above
before they run, and lets the weekly job draft `packs/<date>.md`. It is a seatbelt, not a security boundary.
