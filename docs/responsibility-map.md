# Responsibility map

Each responsibility of a Product PMO lead, and where this repo implements it.


| Responsibility | Where | File |
|---|---|---|
| Portfolio data model and definitions: initiatives, work, teams, capacity, releases, risks, benefits and their links | Portfolio · Operating model | `pmo/model.py`, `docs/data-dictionary.md` |
| Automated dashboards from source systems, data quality and common definitions | Operating model (sources, data quality) | `pmo/operating.py`, `pmo/dashboard.py` |
| Lightweight governance: intake, prioritisation, stages, decision rights | Operating model (decision rights) | `pmo/operating.py` |
| Quarterly and annual planning: objectives and OKRs into a capacity-aligned roadmap | Planning and capacity | `pmo/planning.py` |
| Portfolio reviews and steering forums, decisions tracked to closure | Portfolio (steering pack) · Operating model (cadence) | `pmo/steering.py` |
| Metrics framework: alignment, predictability, flow, quality, investment, capacity, value | Portfolio | `pmo/metrics.py`, `docs/metrics-framework.md` |
| Trends, bottlenecks, capacity constraints; expectations on dates, scope and capacity | Portfolio · Planning and capacity | `pmo/forecast.py`, `pmo/planning.py` |
| Capacity model: demand vs net capacity by team, **skill** and work stream | Portfolio · Planning and capacity | `pmo/metrics.py`, `pmo/planning.py` |
| Allocation proposals and trade-off scenarios; the forum decides, EMs assign people | Planning and capacity · Operating model | `pmo/planning.py`, `pmo/operating.py` |
| Roadmap for AI in the PMO: use cases, pilots, measured impact, scale what works | AI in the PMO | `pmo/plan.py`, `pmo/metrics.py` |
| AI to forecast dates and capacity, predict schedule and dependency risk, early warning | Portfolio (forecast) · Risk and releases | `pmo/forecast.py`, `pmo/signals.py` |
| Generative AI for status summaries, steering packs and RAID updates, with human review | Portfolio · Risk and releases | `pmo/steering.py`, `pmo/signals.py`, `packs/` |
| Responsible AI: security, GDPR, AI governance | Operating model (view for information security) · AI in the PMO | `pmo/operating.py`, `docs/ai-in-the-pmo.md` |
| Portfolio RAID with owners and data-backed escalation | Portfolio · Risk and releases | `pmo/metrics.py`, `pmo/signals.py` |
| Cross-team dependencies and releases planned, sequenced and communicated | Risk and releases | `pmo/planning.py` |
| Fit-for-purpose practices and data and AI literacy | Operating model (cadence) · First 120 days | `pmo/operating.py`, `pmo/plan.py` |
| Financial portfolio management: investment allocation and capitalisation | Portfolio | `pmo/metrics.py` |
