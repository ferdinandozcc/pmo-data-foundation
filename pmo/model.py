"""Portfolio data model: one set of definitions every view, metric and agent reads from.

Links: Objective -> Initiative -> Item; Item -> Team, Sprint, Release; Initiative -> Risk, Dependency, Benefit.
"""
from dataclasses import dataclass, field
from datetime import date

# Shown under every drafted pack. The build and the page both read it from here.
REVIEW = "Draft for human review. Nothing is sent until the PMO lead approves it."

WORK_STREAMS = ["strategic", "support", "tech_debt", "training", "unplanned"]
INVESTMENT_CATEGORIES = ["grow", "run", "transform"]


@dataclass
class Objective:            # strategy / OKR the portfolio serves
    id: str
    title: str
    key_result: str


@dataclass
class Initiative:           # a portfolio item that needs a decision
    id: str
    name: str
    objective_id: str
    investment: str          # grow | run | transform
    stage: str               # intake | discovery | planned | in_delivery | released | benefits_review
    target_date: date
    owner: str


@dataclass
class Team:
    id: str
    name: str
    skill: str
    people: int
    points_per_person_sprint: float
    skills: dict = field(default_factory=dict)   # people by skill, e.g. {"backend": 4, "qa": 1}


@dataclass
class Item:                 # a unit of delivered work, as exported from Jira
    key: str
    team_id: str
    initiative_id: str | None
    work_stream: str         # strategic | support | tech_debt | training | unplanned
    points: int
    sprint: int              # sprint it was committed to
    created: date
    started: date | None
    done: date | None
    release: str | None
    escaped_defect: bool = False
    source_gaps: list = field(default_factory=list)   # fields missing or inconsistent in the source system


@dataclass
class Sprint:
    number: int
    start: date
    end: date


@dataclass
class Risk:                 # RAID: risks, assumptions, issues, dependencies
    id: str
    kind: str                # risk | assumption | issue | dependency
    initiative_id: str
    owner: str
    description: str
    probability: int         # 1-5
    impact: int              # 1-5
    raised: date
    closed: date | None = None
    depends_on: str | None = None   # initiative id, for dependencies
    plan: str | None = None         # the plan item agreed for it: a mitigation, a signal to watch or a change now
    due: date | None = None         # when the owner reports back on the plan item


@dataclass
class Benefit:
    initiative_id: str
    metric: str
    baseline: float
    target: float
    actual: float | None = None


@dataclass
class AiAdoption:           # when a team started using an AI practice; the baseline is everything before
    team_id: str
    use_case: str
    kind: str
    from_sprint: int


@dataclass
class Portfolio:
    objectives: list = field(default_factory=list)
    initiatives: list = field(default_factory=list)
    teams: list = field(default_factory=list)
    sprints: list = field(default_factory=list)
    items: list = field(default_factory=list)
    risks: list = field(default_factory=list)
    benefits: list = field(default_factory=list)
    ai_adoptions: list = field(default_factory=list)
    as_of: date = date(2026, 11, 27)
    target_split: dict = field(default_factory=lambda: {
        "strategic": 0.60, "support": 0.15, "tech_debt": 0.15, "training": 0.05, "unplanned": 0.05})
