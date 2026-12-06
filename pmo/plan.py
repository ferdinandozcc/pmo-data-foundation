"""The AI-in-the-PMO roadmap and the first 90 days / 12 months plan.

Method for AI use cases (pilot, measure, scale): score each use case, measure a baseline, run a two-week pilot
with human review, and scale only if it clears a threshold agreed before the pilot starts. Nothing here is a
result: thresholds are set up front, outcomes are recorded only once a pilot has run.
"""

AI_USE_CASES = [
    {"name": "Steering pack and status summaries", "kind": "Generative AI",
     "value": 5, "feasibility": 5, "risk": 2, "data": 5,
     "baseline": "Hours per week spent writing status and steering material by hand",
     "threshold": "At least 50% less time, zero ungrounded numbers in review",
     "control": "Build fails on any number or date not in the data; a person signs off",
     "stage": "Built in this repo"},
    {"name": "Delivery date forecasts", "kind": "Statistical (Monte Carlo)",
     "value": 5, "feasibility": 5, "risk": 1, "data": 4,
     "baseline": "Accuracy of today's committed dates over the last two quarters",
     "threshold": "P85 date beats the committed date in at least 8 of 10 cases",
     "control": "Shown as odds, never as a promise; the forum decides",
     "stage": "Built in this repo"},
    {"name": "Work-stream tagging of Jira tickets", "kind": "Generative AI (classifier)",
     "value": 4, "feasibility": 4, "risk": 2, "data": 3,
     "baseline": "Share of tickets with no or wrong work stream today",
     "threshold": "At least 90% agreement with a manual sample of 200 tickets",
     "control": "Low-confidence tickets go to the team lead to confirm",
     "stage": "Next pilot"},
    {"name": "Early warning on schedule and dependency risk", "kind": "Rules plus ML",
     "value": 5, "feasibility": 3, "risk": 2, "data": 3,
     "baseline": "Days between a slip starting and it reaching the forum",
     "threshold": "Flags at least 2 sprints earlier, with no more than 1 false alarm in 4",
     "control": "Alerts go to the owner first, not straight to leadership",
     "stage": "Built (rules version)"},
    {"name": "RAID log drafts from delivery signals", "kind": "Generative AI",
     "value": 3, "feasibility": 4, "risk": 3, "data": 3,
     "baseline": "Risks that reach the forum before they are in the RAID log",
     "threshold": "Fewer than 1 missed item per review, owner confirms each draft",
     "control": "Drafts only; nothing enters the log without its owner",
     "stage": "Built (drafts from delivery data)"},
]


def score(u):
    """Higher is better: value and feasibility count double, risk counts against."""
    return 2 * u["value"] + 2 * u["feasibility"] + u["data"] - u["risk"]


def ai_roadmap():
    return sorted(({**u, "score": score(u)} for u in AI_USE_CASES), key=lambda u: -u["score"])


def first_120_days(f):
    """30-60-90-120: each step names its deliverable, who it is agreed with, and what already exists here."""
    return [
        {"window": "Days 1 to 30", "goal": "Listen and baseline",
         "deliverables": ["One-to-ones with the CPTO, the Director of Product & Strategy, the Director of Engineering and every EM",
                          "Map tools, sources and the playbook's cadences; measure predictability, flow and the work-stream split",
                          "Data quality per team, published to the EMs before anything reaches leadership",
                          "Agree decision rights and the PMO operating model with Product and Engineering"],
         "with": "Director, Product & Strategy and Director of Engineering",
         "starting_point": "Data model, data dictionary and decision-rights matrix in this repo"},
        {"window": "Days 31 to 60", "goal": "One source of truth",
         "deliverables": ["First automated dashboard fed from Jira, Git and CI/CD, retiring one manual report",
                          "Intake, prioritisation and stage gates drafted with Product Owners",
                          "Capacity model by team and work stream agreed with the EMs",
                          "Portfolio review starts every sprint, decisions logged to closure"],
         "with": "EMs and Product Owners",
         "starting_point": "Portfolio tab and the operating model"},
        {"window": "Days 61 to 90", "goal": "AI with control",
         "deliverables": ["First AI pilot: steering pack and status summaries, two weeks, human review",
                          "Early-warning rules switched on, alerts to owners first",
                          "Release plan with dependency sequencing for the next core platform release",
                          "Scale, fix or stop against the threshold agreed up front"],
         "with": "Director of Engineering, Information Security",
         "starting_point": "AI tab, early warning and release plan"},
        {"window": "Days 91 to 120", "goal": "First planning cycle on the new foundation",
         "deliverables": ["Quarterly planning run on measured capacity: objectives and OKRs into a capacity-aligned roadmap",
                          "Trade-off scenarios taken to the forum; EMs assign people",
                          "Skill dimension added to the capacity model with the EMs",
                          "12-month targets proposed against the baseline; data and AI literacy playbook for teams"],
         "with": "CPTO decides; Director, Product & Strategy owns",
         "starting_point": "Planning and capacity tab: OKR roadmap, scenarios, skills"},
    ]


def first_90_days(f):   # kept for backwards compatibility
    return first_120_days(f)[:3]


def first_12_months(f):
    """Outcomes measured against the baseline, using the metrics computed in this repo."""
    strategic = [v["split_pct"]["strategic"] for v in f["capacity"].values()]
    avg_strategic = round(sum(strategic) / len(strategic), 1)
    return [
        {"outcome": "One trusted, automated source of truth used in every steering forum",
         "measure": "Share of forum decisions taken on the dashboard", "baseline": "Not measured yet",
         "target": "All forums"},
        {"outcome": "More predictable delivery",
         "measure": "Planned vs delivered", "baseline": f"{f['predictability']['average_pct']}%", "target": "85%"},
        {"outcome": "Better forecasts",
         "measure": "Forecast accuracy (P85 vs actual date)", "baseline": "Starts with the first forecasts",
         "target": "8 in 10 on time"},
        {"outcome": "Capacity-driven planning by work stream",
         "measure": "Average strategic share across teams", "baseline": f"{avg_strategic}%",
         "target": "60% (agreed split)"},
        {"outcome": "Less manual status reporting",
         "measure": "Hours per week on status material", "baseline": "Measured in days 1 to 30",
         "target": "To be agreed"},
    ]
