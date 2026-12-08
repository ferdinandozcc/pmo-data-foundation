"""The PMO operating model: who decides what, when the PMO meets the organisation, and where the data comes from.

Designed for a product organisation that already runs its own playbook (Kanban-inspired, continuous planning,
two-week sprints) in a matrix of development teams, engineering leadership, lead developers and product ownership.
The PMO adds no new ceremonies to the teams: it reads data from the ones that exist and owns three forums above them.
"""
from collections import Counter

from .model import Portfolio

ROLES = [
    ("CPTO", "Chief Product & Technology Officer", "Principal consumer of portfolio insight: progress, risk, investment"),
    ("DPS", "Director, Product & Strategy", "PMO's line manager; portfolio planning, governance, strategy execution"),
    ("DoE", "Director of Engineering", "Capacity, delivery flow, release planning, engineering metrics, ways of working"),
    ("EM", "Engineering Managers", "Capacity, allocation of people, delivery data and planning inputs per team"),
    ("PO", "Product Owners / PMs", "Backlog, scope and value per initiative"),
    ("LD", "Lead developers / architecture", "Technical dependencies, sequencing, estimates"),
    ("PMO", "PMO Lead", "Data foundation, governance, forums, capacity model, AI in the PMO"),
    ("QA", "QA", "Release readiness and quality gates"),
    ("FIN", "Finance", "Budget, capitalisation policy, investment tracking"),
    ("SEC", "Information security", "Data protection, AI governance, security gates"),
]

# D = decides, A = accountable for running it, C = consulted, I = informed, R = provides input
DECISION_RIGHTS = [
    ("Intake: accept a request into the portfolio", {"DPS": "D", "PMO": "A", "PO": "R", "DoE": "C", "LD": "C", "CPTO": "I"}),
    ("Prioritisation: rank initiatives on the agreed criteria", {"DPS": "D", "PMO": "A", "PO": "R", "DoE": "C", "CPTO": "I"}),
    ("Quarterly plan: objectives and OKRs into a capacity-aligned roadmap", {"CPTO": "D", "DPS": "A", "PMO": "R", "DoE": "C", "EM": "C", "FIN": "I"}),
    ("Capacity allocation across initiatives and trade-off scenarios", {"DPS": "D", "DoE": "D", "PMO": "A", "EM": "C", "CPTO": "I"}),
    ("Assignment of people to work", {"EM": "D", "DoE": "C", "PMO": "I"}),
    ("Stage gate: discovery to delivery", {"DPS": "D", "PO": "A", "LD": "C", "PMO": "R", "SEC": "C"}),
    ("Release scope and go/no-go", {"DoE": "D", "QA": "C", "EM": "R", "PO": "C", "PMO": "A", "DPS": "I"}),
    ("Cross-team dependency sequencing", {"DoE": "D", "LD": "R", "EM": "C", "PMO": "A"}),
    ("Escalation of a date, scope or capacity risk", {"CPTO": "D", "DPS": "C", "DoE": "C", "PMO": "A"}),
    ("Scale, fix or stop an AI use case in the PMO", {"DPS": "D", "SEC": "C", "DoE": "C", "PMO": "A", "CPTO": "I"}),
    ("Metric and data definitions", {"PMO": "A", "DPS": "D", "DoE": "D", "EM": "C", "FIN": "C"}),
    ("Capitalisation policy", {"FIN": "D", "PMO": "R", "DPS": "C"}),
]

CADENCE = [
    {"rhythm": "Continuous planning (weekly)", "exists": True, "owner": "Product Owners with EMs",
     "pmo_role": "Reads it, doesn't run it: intake queue, ageing items, dependency changes",
     "artefact": "Dependency and risk changes since last week, drafted automatically"},
    {"rhythm": "Two-week sprint (team level)", "exists": True, "owner": "Teams and EMs",
     "pmo_role": "No new ceremony. Data refreshed from Jira, Git and CI/CD at sprint close",
     "artefact": "Predictability, flow and work-stream split per team"},
    {"rhythm": "Portfolio review (every sprint, 45 min)", "exists": False, "owner": "PMO with DPS and DoE",
     "pmo_role": "Runs it: decisions and actions tracked to closure",
     "artefact": "Steering pack drafted by AI, grounded in the data, approved by a person"},
    {"rhythm": "Release planning (per core platform release)", "exists": False, "owner": "DoE with EMs, QA and PMO",
     "pmo_role": "Sequences dependencies, forecasts scope in or out, drafts the communication",
     "artefact": "Release plan with go/no-go criteria and customer impact"},
    {"rhythm": "Quarterly planning", "exists": False, "owner": "DPS with PMO, CPTO decides",
     "pmo_role": "Prepares demand vs capacity, scenarios and the draft roadmap",
     "artefact": "Capacity-aligned roadmap and the trade-offs taken"},
    {"rhythm": "Annual planning", "exists": False, "owner": "CPTO and DPS",
     "pmo_role": "Investment split, objectives and baseline for the year",
     "artefact": "Annual investment allocation and OKR baseline"},
]

SOURCES = [
    ("Initiative, objective, stage, owner", "Jira Product Discovery / epics", "Confluence for business cases"),
    ("Work item, work stream, points, sprint", "Jira issues and sprints", "Work stream as a required field"),
    ("Started and done dates, cycle time", "Jira status history", "Transitions, not the 'resolved' field"),
    ("Release, deployments", "CI/CD and Git tags", "Release version on each item"),
    ("Escaped defects", "Jira bugs linked to releases", "Found in production flag"),
    ("Capacity: people by team and skill", "HR or time tool, confirmed by EMs", "Net of leave and support rota"),
    ("Cost, capex and opex", "Finance and time tool", "Policy owned by Finance"),
    ("Risks, dependencies, decisions", "RAID register (Jira or Confluence)", "Owner and date required"),
    ("Benefits", "Product analytics and finance", "Baseline captured at intake"),
]


def data_quality(p: Portfolio):
    """Share of work items per team with complete source data, and the most common gap.
    The PMO publishes this to the EMs before any metric reaches leadership."""
    names = {t.id: t.name for t in p.teams}
    out = []
    for t in p.teams:
        items = [i for i in p.items if i.team_id == t.id and i.created <= p.as_of]
        gaps = [g for i in items for g in i.source_gaps]
        complete = sum(1 for i in items if not i.source_gaps)
        top = Counter(gaps).most_common(1)
        pct = round(100 * complete / len(items), 1) if items else 100.0
        out.append({"team": names[t.id], "items": len(items), "complete_pct": pct,
                    "top_gap": top[0][0] if top else "none",
                    "status": "ready" if pct >= 90 else "fix before reporting" if pct < 85 else "watch"})
    return out


def stakeholder_views(f, ext):
    """What each key relationship needs from the PMO, computed from the same facts."""
    fc = f["forecast"]
    off = [x["name"] for x in fc if x["status"] == "off track"]
    risk = [x["name"] for x in fc if x["status"] == "at risk"]
    top = f["raid"][:2]
    inv = ", ".join(f"{k} {v}%" for k, v in f["investment"].items())
    low = [o["objective"] for o in ext["okr"] if o["confidence"] == "low"]
    sk = ext["skills"][0]
    slips = [r["initiative"] for r in ext["releases"]["rows"] if r["slips"]]
    overloaded = sorted(f["demand_vs_capacity"].items(), key=lambda kv: -kv[1]["load_pct"])[0]
    dq_fix = [d["team"] for d in ext["data_quality"] if d["status"] != "ready"]
    worst_split = min(f["capacity"].items(), key=lambda kv: kv[1]["split_pct"]["strategic"])
    return [
        {"who": "CPTO", "question": "Progress, risk and investment, in one page",
         "lines": [f"{len(fc) - len(off) - len(risk)} on track, {len(risk)} at risk, {len(off)} off track",
                   "Top risks: " + "; ".join(f"{r['id']} ({r['owner']})" for r in top),
                   f"Investment split: {inv}",
                   "Decisions needed are in the steering pack, with options"]},
        {"who": "Director, Product & Strategy", "question": "Is the roadmap still achievable with the capacity we have?",
         "lines": [f"Objectives at low confidence: {len(low)} of {len(ext['okr'])}",
                   f"Highest load: {overloaded[0]} at {overloaded[1]['load_pct']}% of net capacity",
                   f"{len(ext['scenarios'])} trade-off scenarios ready for the forum",
                   "Quarterly plan draft built on measured capacity"]},
        {"who": "Director of Engineering", "question": "Flow, releases and engineering health",
         "lines": [f"Predictability {f['predictability']['average_pct']}%, cycle time P85 {f['flow']['cycle_time_p85']} days",
                   f"Escaped defects {f['quality']['escape_rate_pct']}%",
                   f"Releases with a slip at P85: {len(slips)}",
                   f"Skill constraint: {sk['skill']} at {sk['load_pct']}%"]},
        {"who": "Engineering Managers", "question": "My team's capacity, data and planning inputs",
         "lines": [f"Lowest strategic share: {worst_split[0]} at {worst_split[1]['split_pct']['strategic']}% vs 60% target",
                   "Teams to fix source data first: " + (", ".join(dq_fix) if dq_fix else "none"),
                   "Ageing work routed to the EM, not the RAID log",
                   "Assignment of people stays with the EMs"]},
        {"who": "Finance", "question": "Investment and capitalisation",
         "lines": [f"Capitalisable share {f['capitalisation']['capex_pct']}%, expensed {f['capitalisation']['opex_pct']}%",
                   "Policy owned by Finance; PMO supplies clean effort data",
                   f"Investment split: {inv}"]},
        {"who": "Information security and AI governance", "question": "Is AI in the PMO used responsibly?",
         "lines": ["Only aggregated delivery data goes to models; no personal data",
                   "Every AI output reviewed by a person before it reaches leadership",
                   "Steering pack build fails on any number not in the data",
                   "Each AI use case has a control and a scale threshold"]},
    ]
