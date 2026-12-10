# Intake form

Every request for delivery capacity enters the portfolio here, whoever sends it. One page; if it needs more, it is not ready.

## The request

| Field | What to write |
|---|---|
| Title | A name a CPTO would recognise in a list |
| Requested by | Name and team |
| Problem | What is broken or missing today, for whom, and how we know |
| Objective it serves | One of this year's objectives (see the data dictionary). "None" is allowed and visible |
| Investment type | Grow, run or transform |
| Customers affected | Named customers or segments, and any contractual date |
| Value | The metric that should move, its baseline today, and the target |
| Rough size | S (under a sprint for one team), M (one team, under a quarter), L (several teams or longer) |
| Dependencies | Teams, platforms or vendors this needs |
| Risks | Including data protection, security and regulation (GDPR, EU AI Act for AI) |
| Uses AI? | If yes, it also needs an entry in the AI use case register |
| Owner | The product owner accountable for the value |

## What happens next

1. The PMO checks the form is complete within two working days, and sends it back if not.
2. It is scored on the shared criteria (value, strategic fit, effort, risk, dependencies) and enters the ranked queue.
3. The Director, Product & Strategy accepts or declines it at the next portfolio review. The decision and the reason are logged.
4. Accepted requests get a target quarter from capacity, not a date from optimism. A date comes from the forecast once work starts.

## What the form is not

It is not a business case for small work. Size S requests skip the value section and go straight to the team's backlog with a work-stream label.

## Requests from customers: one-off, reusable or product

A request from an insurer gets three more questions, because the same need often arrives from several customers in different words.

1. **How many insurers want it?** The one who asked, plus any who asked for the same thing. Account owners check the open requests before logging a new one.
2. **Does it change the core platform's data or processes?**
3. **Does it need AI?** If yes, it also goes in the AI register before anything is built.

The route follows from the answers, in code (`pmo/intake.py`), so the same request gets the same answer whoever asks.

| Insurers | Core change | Route |
|---|---|---|
| One | No | **One-off.** Built and billed by the implementation team for that insurer |
| Several | No | **Reusable capability.** Built once on the platform: an agent if it needs AI, an accelerator if not |
| Several | Yes | **Product feature.** Into the roadmap through the portfolio forum, planned against capacity |
| One | Yes | **Forum decides.** A core change for one customer is a fork risk; the forum weighs it against the deal |

Every routed request is logged with its effort and the insurers it serves, so after a year the forum can see whether building once is paying back. The live view is on the [Planning tab](https://ferdinandozcc.github.io/pmo-data-foundation/#planning).
