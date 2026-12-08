"""Writes the parts of the PMO playbook that must match the code: decision rights and the cadence.

  python -m pmo.playbook        # regenerates playbook/02-decision-rights.md and playbook/03-cadence.md

A test fails if the committed files drift from pmo/operating.py, so the playbook a team reads and the
rules the dashboard applies are always the same.
"""
from __future__ import annotations

from pathlib import Path

from .operating import CADENCE, DECISION_RIGHTS, ROLES

ROOT = Path(__file__).resolve().parent.parent / "playbook"
LEGEND = "D decides · A runs it and is accountable · R provides input · C consulted · I informed"


def decision_rights_md() -> str:
    codes = [r[0] for r in ROLES]
    head = "| Decision | " + " | ".join(codes) + " |\n|---|" + "---|" * len(codes) + "\n"
    rows = "".join("| " + d + " | " + " | ".join(m.get(c, "") for c in codes) + " |\n" for d, m in DECISION_RIGHTS)
    roles = "".join(f"| {c} | {name} | {what} |\n" for c, name, what in ROLES)
    return ("# Decision rights\n\nWho decides what, agreed in the first month and reviewed every quarter. "
            "The PMO proposes and runs each process; it decides nothing on its own.\n\n"
            f"{LEGEND}\n\n{head}{rows}\n## Roles\n\n| Code | Role | What they need from the PMO |\n|---|---|---|\n{roles}\n"
            "_Generated from `pmo/operating.py` by `python -m pmo.playbook`. Edit the code, not this file._\n")


def cadence_md() -> str:
    rows = "".join(f"| {c['rhythm']} | {'Already exists' if c['exists'] else 'New'} | {c['owner']} | "
                   f"{c['pmo_role']} | {c['artefact']} |\n" for c in CADENCE)
    return ("# Cadence\n\nThe PMO adds no ceremony at team level. It reads the rhythms that already exist "
            "and runs three forums above them.\n\n| Rhythm | Status | Owner | PMO's role | What it produces |\n"
            f"|---|---|---|---|---|\n{rows}\n"
            "**Time budget.** The new forums add about three and a half hours a month for a lead who attends all "
            "of them, and each one must retire a status meeting or a manual report. If a forum stops producing "
            "decisions, it is cancelled.\n\n"
            "_Generated from `pmo/operating.py` by `python -m pmo.playbook`. Edit the code, not this file._\n")


FILES = {"02-decision-rights.md": decision_rights_md, "03-cadence.md": cadence_md}

if __name__ == "__main__":
    for name, fn in FILES.items():
        (ROOT / name).write_text(fn())
        print("wrote playbook/" + name)
