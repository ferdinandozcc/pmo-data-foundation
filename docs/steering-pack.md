# Steering pack (draft for human review)

Facts as of 2026-11-27.

Predictability: sprint 12 delivered 103 of 162 planned (63.6%).

Off track: Billing performance and scale has a 0% chance of meeting 2027-02-05; P85 2027-04-18.
Off track: Document intake automation for underwriting has a 16% chance of meeting 2027-02-19; P85 2027-03-07. Waits on Portfolio data platform (lakehouse).
At risk: Pricing rules engine upgrade has a 56% chance of meeting 2027-03-19; P85 2027-03-21.

Top RAID item (R8, score 20): Billing performance and scale's target date is not supported by the team's throughput. Owner: PM Billing. Due 2026-12-15.

Demand exceeds capacity: Policy, Claims, Billing, AI Platform, Data Platform.

Already decided:
- D1, Billing performance and scale: defer Release automation and test coverage one quarter. 1 open action, 1 overdue. Review 2027-01-08.
  - D1.5: Agree a support range per sprint for Billing and name a support owner (R9). Owner: EM Billing. Due 2026-12-18; overdue by 13 days.

AI use on hold:
- AI-drafted data migration scripts: until 1 missing control is in place; also slower than before so far.
- Life underwriting risk scoring assistant: until 3 missing controls are in place.

Decisions needed:
- Agree how Data Platform delivers Document intake's ingestion API (R1, no plan), or re-date it.
- Protect Pricing rules engine upgrade from late UAT test data (R2, no plan).
- Confirm trade-offs for over-committed teams.

Grounding check: {"passed": true, "ungrounded_numbers": [], "missing_initiatives": [], "top_risk_missing": false, "missing_decisions": []}
