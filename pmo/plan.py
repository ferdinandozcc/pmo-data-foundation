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
     "stage": "Next pilot"},
    {"name": "RAID log updates from meeting notes", "kind": "Generative AI",
     "value": 3, "feasibility": 4, "risk": 3, "data": 3,
     "baseline": "Actions and risks missing from the RAID log after reviews",
     "threshold": "Fewer than 1 missed item per review, owner confirms each draft",
     "control": "Drafts only; nothing enters the log without its owner",
     "stage": "Later"},
]


def score(u):
    """Higher is better: value and feasibility count double, risk counts against."""
    return 2 * u["value"] + 2 * u["feasibility"] + u["data"] - u["risk"]


def ai_roadmap():
    return sorted(({**u, "score": score(u)} for u in AI_USE_CASES), key=lambda u: -u["score"])


def first_90_days(f):
    """Each step names its deliverable and what already exists in this repo to start from."""
    return [
        {"window": "Days 1 to 30", "goal": "Baseline",
         "deliverables": ["Map tools, data sources, cadences and capacity by team and work stream",
                          "Measure today's planned vs delivered, cycle time and work-stream split",
                          "Agree the target PMO operating model with Product and Engineering leadership"],
         "starting_point": "Data model and metric definitions in this repo, to adapt to the real sources"},
        {"window": "Days 31 to 60", "goal": "First automated dashboard",
         "deliverables": ["One dashboard on a few agreed KPIs, fed straight from Jira, Git and CI/CD",
                          "Retire at least one manual reporting cycle",
                          "Draft intake, prioritisation and capacity processes"],
         "starting_point": "The dashboard in this repo, rebuilt on every push"},
        {"window": "Days 61 to 90", "goal": "First AI pilot under way",
         "deliverables": ["Pick the first AI use cases with the scoring on the AI tab",
                          "Run a two-week pilot on generated status summaries, with human review",
                          "Decide scale, fix or stop against the threshold agreed up front"],
         "starting_point": "The grounded steering pack and its build check"},
    ]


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
