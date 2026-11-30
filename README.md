# PMO data foundation

<a href="https://ferdinandozcc.github.io/pmo-data-foundation/"><img src="docs/hero.png" alt="PMO data foundation: delivery metrics, capacity, Monte Carlo forecasts and a checked AI steering pack" width="100%"></a>

**[▶ Open the live dashboard](https://ferdinandozcc.github.io/pmo-data-foundation/)** (no install, works on a phone)

**In 30 seconds.** Most PMOs report status by hand, so leaders get opinions a week late. This builds the alternative: status computed from the source data, delivery dates given as odds instead of promises, and a steering pack drafted by AI that cannot state a number the data does not contain.

*Synthetic data for a fictional core-insurance software vendor. The method is the point.*

## Why
Most PMOs report status by hand, so leaders get opinions with a week's delay. This repo shows the alternative: status computed from source data (Jira, Git, CI/CD), with AI used where it saves time and controls where it could mislead.

## What it does

| Piece | File | What it answers |
|---|---|---|
| Portfolio data model | `pmo/model.py`, `docs/data-dictionary.md` | Objectives → initiatives → work → teams, sprints, releases, risks, benefits, with one set of definitions |
| Metrics framework | `pmo/metrics.py`, `docs/metrics-framework.md` | Predictability, flow, quality, investment allocation, capacity, risk, value |
| Capacity model | `pmo/metrics.py` | Actual split by work stream (strategic, support, tech debt, training, unplanned) vs target; demand vs net capacity per team |
| Delivery forecast | `pmo/forecast.py` | P50 and P85 dates and the chance of hitting each target, from each team's own throughput |
| Steering pack | `pmo/steering.py` | A draft for the steering forum; the build fails if it contains a number or date not in the data, or omits an at-risk initiative |
| Dashboard | `pmo/dashboard.py` → `docs/index.html` | One self-contained page, rebuilt on every push |

## What the sample portfolio shows
Six initiatives across five teams. Predictability is around two thirds of committed points; strategic work is squeezed by support in the backend teams; demand exceeds capacity everywhere over the next six sprints; two initiatives are off track, one of them because of a cross-team dependency on the data platform. The point isn't the numbers: it's that every one of them is computed, traceable and the same for everyone.

## Run it
```
pip install -r requirements.txt
python -m pytest -q          # data model, metrics, forecast and grounding-check tests
python build.py              # rebuilds data/, docs/index.html and docs/steering-pack.md
PMO_MODE=llm ANTHROPIC_API_KEY=... python build.py   # narrative written by Claude, same check applies
```
CI runs the tests and the build on every push; a steering pack that isn't grounded in the data fails the build.

## A first 90 days, the way I'd run it
1. **Baseline:** map current tools, data sources, cadences and capacity by team and work stream; agree the target PMO operating model.
2. **One dashboard that replaces one manual report,** built on a few agreed KPIs, drawn straight from source systems.
3. **Draft intake, planning and capacity processes** with product and engineering leadership: just enough process, removed when it stops adding value.
4. **First AI pilot:** generated status summaries and steering packs with human review, measured on hours saved.

See `docs/ai-in-the-pmo.md` for the AI use cases and controls.
