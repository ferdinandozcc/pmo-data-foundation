"""Synthetic portfolio for a fictional core-insurance-platform vendor. Seeded, so every run is identical.
Nothing here is real company data."""
import json
import random
from dataclasses import asdict
from datetime import date, timedelta

from .model import AiAdoption, Benefit, Initiative, Item, Objective, Portfolio, Risk, Sprint, Team

SPRINT_DAYS = 14
FIRST_SPRINT = date(2026, 6, 1)
AI_TEST_GEN_FROM = 7   # sprint from which Policy uses AI-generated regression tests


def build(seed: int = 7) -> Portfolio:
    rnd = random.Random(seed)
    p = Portfolio()
    p.objectives = [
        Objective("O1", "Faster time to market for insurers", "Cut product configuration time by 50%"),
        Objective("O2", "Trusted AI inside the core platform", "3 AI capabilities live with human-in-the-loop"),
        Objective("O3", "Predictable, high-quality releases", "90% of release scope delivered as planned"),
    ]
    p.teams = [
        Team("T1", "Policy", "backend", 7, 5.0),
        Team("T2", "Claims", "backend", 6, 5.0),
        Team("T3", "Billing", "backend", 5, 5.0),
        Team("T4", "AI Platform", "ml", 5, 4.0),
        Team("T5", "Data Platform", "data", 4, 4.5),
    ]
    p.initiatives = [
        Initiative("I1", "Pricing rules engine upgrade", "O1", "grow", "in_delivery", date(2027, 3, 19), "PM Policy"),
        Initiative("I2", "Claims straight-through processing", "O1", "grow", "in_delivery", date(2027, 3, 26), "PM Claims"),
        Initiative("I3", "Document intake automation for underwriting", "O2", "transform", "in_delivery", date(2027, 2, 19), "PM AI"),
        Initiative("I4", "Portfolio data platform (lakehouse)", "O2", "transform", "in_delivery", date(2027, 2, 26), "PM Data"),
        Initiative("I5", "Billing performance and scale", "O3", "run", "in_delivery", date(2027, 2, 5), "PM Billing"),
        Initiative("I6", "Release automation and test coverage", "O3", "run", "planned", date(2027, 3, 26), "EM Platform"),
    ]
    p.sprints = [Sprint(n, FIRST_SPRINT + timedelta(days=SPRINT_DAYS * (n - 1)),
                        FIRST_SPRINT + timedelta(days=SPRINT_DAYS * n - 1)) for n in range(1, 21)]
    team_init = {"T1": ["I1"], "T2": ["I2"], "T3": ["I5", "I6"], "T4": ["I3"], "T5": ["I4"]}
    stream_w = {"T1": [55, 20, 15, 5, 5], "T2": [50, 25, 12, 5, 8], "T3": [45, 25, 20, 3, 7],
                "T4": [70, 5, 10, 10, 5], "T5": [60, 10, 20, 5, 5]}
    streams = ["strategic", "support", "tech_debt", "training", "unplanned"]
    as_of_sprint = 1 + (p.as_of - FIRST_SPRINT).days // SPRINT_DAYS   # current sprint number
    k = 0
    for t in p.teams:
        cap = t.people * t.points_per_person_sprint
        for sp in p.sprints:
            if sp.number > as_of_sprint + 6:
                break
            committed = cap * rnd.uniform(1.0, 1.25)              # teams tend to over-commit
            load = 0
            while load < committed:
                k += 1
                ws = rnd.choices(streams, stream_w[t.id])[0]
                pts = rnd.choice([1, 2, 3, 5, 8])
                load += pts
                init = rnd.choice(team_init[t.id]) if ws == "strategic" else None
                created = sp.start - timedelta(days=rnd.randint(0, 20))
                if sp.number < as_of_sprint:
                    finished = rnd.random() < (0.82 if t.id != "T4" else 0.70)
                    started = sp.start + timedelta(days=rnd.randint(0, 6))
                    days = rnd.randint(1, 12) if finished else None
                    done = started + timedelta(days=days) if finished else None
                    if done and t.id == "T1" and sp.number >= AI_TEST_GEN_FROM:
                        # synthetic effect of AI test generation: work waits less once started, same finish date
                        started = done - timedelta(days=max(1, round(days * 0.5)))
                    if done and done > p.as_of:
                        done = None
                    if not finished and rnd.random() < 0.6:   # spillover returned to the backlog
                        started = None
                elif sp.number == as_of_sprint:
                    started = sp.start + timedelta(days=rnd.randint(0, 6)) if rnd.random() < 0.7 else None
                    done = None
                else:
                    started, done = None, None
                if started and started > p.as_of:
                    started = None
                p.items.append(Item(f"{t.name[:3].upper().strip()}-{k}", t.id, init, ws, pts, sp.number, created,
                                    started, done, f"R{(sp.number + 1) // 2}" if done else None,
                                    escaped_defect=bool(done) and rnd.random() < 0.06))
    # skill mix per team (people by skill); used by the skill dimension of the capacity model
    mix = {"T1": {"backend": 4, "frontend": 1, "qa": 2}, "T2": {"backend": 3, "frontend": 1, "qa": 1, "data": 1},
           "T3": {"backend": 4, "qa": 1}, "T4": {"ml": 3, "backend": 1, "data": 1}, "T5": {"data": 3, "backend": 1}}
    for t in p.teams:
        t.skills = mix[t.id]
    # source data quality: a separate seed so the delivery data above is unchanged
    q = random.Random(seed + 100)
    gap_rate = {"T1": 0.04, "T2": 0.12, "T3": 0.18, "T4": 0.08, "T5": 0.05}
    for it in p.items:
        if q.random() < gap_rate[it.team_id]:
            it.source_gaps.append(q.choice(["work stream label missing", "no estimate", "epic link missing",
                                            "resolved without a start date"]))
    p.risks = [
        Risk("R1", "dependency", "I3", "EM AI", "Document intake needs the lakehouse ingestion API from Data Platform",
             3, 5, date(2026, 9, 14), depends_on="I4"),
        Risk("R2", "risk", "I1", "PM Policy", "Pricing engine UAT with pilot insurer may slip if test data is late", 3, 4, date(2026, 10, 5)),
        Risk("R3", "issue", "I5", "EM Billing", "Performance environment unavailable two days a week", 4, 3, date(2026, 10, 20),
             plan="Fixed performance-test days for Billing, or a second environment costed for the forum",
             due=date(2026, 12, 18)),
        Risk("R4", "assumption", "I2", "PM Claims", "Pilot insurer accepts phased rollout of straight-through claims", 2, 4, date(2026, 8, 3)),
        Risk("R5", "risk", "I4", "EM Data", "GDPR data-processing review for model training data not yet scheduled", 3, 5, date(2026, 11, 2)),
        Risk("R6", "dependency", "I6", "EM Platform", "Release automation waits on CI runner capacity from IT", 2, 3, date(2026, 7, 6),
             closed=date(2026, 9, 1), depends_on=None),
        # Billing pre-mortem, 10 December 2026: the top three reasons are R8, R9 and R3 (docs/decisions)
        Risk("R8", "risk", "I5", "PM Billing", "The target date is not supported by the team's throughput", 5, 4,
             date(2026, 12, 10), plan="Decision memo to the forum: defer, cut scope or re-date", due=date(2026, 12, 15)),
        Risk("R9", "risk", "I5", "EM Billing", "Billing is asked for more than it can deliver, and support takes "
             "more than the agreed share", 4, 4, date(2026, 12, 10),
             plan="Agree a support range per sprint and name a support owner", due=date(2026, 12, 18)),
        # Insurer notes for decision D1, 10 December 2026: Vistula Life's go-live holds, with almost no margin
        Risk("R10", "risk", "I5", "Account owner, Vistula Life", "Vistula Life's go-live holds after decision D1, "
             "but with days of margin, not weeks", 3, 4, date(2026, 12, 10),
             plan="Confirm the date with Vistula Life after the D1 review", due=date(2027, 1, 8)),
    ]
    p.benefits = [
        Benefit("I1", "Days to configure a new product", 60, 30, None),
        Benefit("I5", "Billing batch run time (minutes)", 240, 120, 150),
        Benefit("I3", "Submissions processed without manual re-keying (%)", 0, 40, None),
    ]
    p.ai_adoptions = [
        AiAdoption("T1", "AI-generated regression tests", "Generative AI in testing", AI_TEST_GEN_FROM),
        AiAdoption("T2", "AI-assisted product configuration", "Generative AI copilot", 9),
        AiAdoption("T3", "AI-drafted data migration scripts", "Generative AI copilot", 8),
    ]
    return p


def to_json(p: Portfolio, path: str):
    def conv(o):
        return o.isoformat() if isinstance(o, date) else o
    data = {k: [asdict(x) for x in v] if isinstance(v, list) else v
            for k, v in p.__dict__.items()}
    with open(path, "w") as f:
        json.dump(data, f, default=conv, indent=1)
