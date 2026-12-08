# Jira setup

The metrics need five things from Jira. Nothing else changes in how teams work.

| Need | Setup | Why |
|---|---|---|
| Work stream on every item | A required field or a label `stream-<strategic|support|tech_debt|training|unplanned>` | Capacity split, and the support load the roadmap competes with |
| Initiative on every epic | A label `initiative-<id>` on the epic | Effort and forecasts per initiative |
| Committed sprint | The sprint an item was committed to, kept even when it spills | Planned vs delivered |
| Status history | The default workflow, with "In progress" and "Done" mapped | Cycle time from transitions, not from the resolved field |
| Release version | Fix version on each item | Release scope and customer impact |

## Queries the PMO runs

```
# Items with no work stream: a data-quality defect, sent to the team's EM
project = PMO AND issuetype != Epic AND labels not in (stream-strategic, stream-support, stream-tech_debt, stream-training, stream-unplanned)

# Ageing work: in progress for more than 14 days
project = PMO AND statusCategory = "In Progress" AND statusCategoryChangedDate <= -14d

# Committed this sprint and not done
project = PMO AND sprint in openSprints() AND statusCategory != Done
```

## Data quality before metrics

Each team sees its own completeness score before any metric reaches leadership. A team below 90% complete gets its numbers marked "provisional" on the dashboard until it is fixed with the EM. The connector in `connectors/jira.py` uses the same labels.
