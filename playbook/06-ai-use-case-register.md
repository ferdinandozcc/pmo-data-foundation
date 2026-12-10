# AI use case register

Every use of AI in the PMO's own work, and every AI request that reaches the portfolio, gets one row. No row, no pilot.

| Field | What to write |
|---|---|
| Use case | What the AI does, in one sentence |
| Owner | The person accountable for its output |
| EU AI Act tier | Prohibited, high risk, limited (transparency) or minimal, with the reason |
| Data used | What goes to the model. Personal data: none, or the legal basis and the DPO's approval |
| Human oversight | Who reviews the output before it is used, and what they check |
| Control | The automatic check, such as a grounding check on numbers or an evaluation set |
| Baseline | The measure today, before the pilot |
| Pass bar | The result that justifies scaling, agreed before the pilot starts |
| Status | Proposed, piloting, scaled, fixed or stopped, with the date and the decision maker |
| Cost | Model cost per run or per month, against the hours it saves |

## How a use case moves

1. **Proposed.** Scored on value, feasibility, data readiness and risk.
2. **Piloting.** Two weeks on real work, with human review of every output.
3. **Decision.** The Director, Product & Strategy scales, fixes or stops it, with Information Security consulted. A pilot that misses its bar is not scaled, however good it looks.
4. **Monitoring.** Cost, accuracy and incidents reviewed every quarter. A scaled use case that stops paying for itself is switched off.

The live version of this register, with the use cases built in this repo, is the [AI in the PMO tab](https://ferdinandozcc.github.io/pmo-data-foundation/#ai).

## The AI value ledger

Once a use case is live, it moves to the ledger on the same tab. The ledger answers the three questions a steering forum and an AI steering group ask of any AI in the portfolio, whether it helps teams deliver, ships inside the product, or runs the PMO itself.

- **What does it cost?** Seats or hosting for delivery and product uses, stated as assumptions until finance confirms them. For the PMO's own agents, the real cost of every run, read from the GitHub Actions logs by `connectors/ai_runs.py`.
- **What did it change?** The before and after test for delivery practices, the pilot result for product features, and the approved outputs for the PMO's agents.
- **Is it under control?** The controls depend on the risk class. Every use needs a person reviewing the output and a way to switch it off without stopping the core. Data must stay in the EU when the use touches personal data. A high-risk use under the EU AI Act, such as risk scoring for life and health underwriting, also needs a risk management file, data governance, logging and a conformity assessment before it can scale.

The decision is computed from those three answers, never typed. A use with a missing control is on hold, whatever its results. A use that made teams slower is stopped or redesigned. A gain confirmed against the baseline scales. Everything else keeps being measured.
