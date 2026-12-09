# PMO in a box

What I would bring on day one: the templates a Product PMO needs to start running, written so a team can adopt them without a new tool. Each file is plain Markdown, so it imports into Confluence as a page (paste it, or use Confluence's Markdown import), and the Jira setup works on any Jira Cloud site.

| File | Use it for | When |
|---|---|---|
| [01 Intake form](01-intake-form.md) | Every request enters the portfolio the same way | From week 3 |
| [02 Decision rights](02-decision-rights.md) | Who decides what, agreed before the first forum | Weeks 1 to 4 |
| [03 Cadence](03-cadence.md) | The three forums the PMO runs, and their time budget | From week 5 |
| [04 Steering pack template](04-steering-pack.md) | One page per forum, every number from the data | Every forum |
| [05 Jira setup](05-jira-setup.md) | The fields, labels and queries the metrics need | Weeks 2 to 6 |
| [06 AI use case register](06-ai-use-case-register.md) | Every AI use in the PMO, with its tier, owner and control | Before the first AI pilot |
| [07 Pre-mortem](07-pre-mortem.md) | Plan ahead of the issues: imagine the date has failed, ask why, and turn the top reasons into plan items | Before every commitment and release go/no-go |
| [Data dictionary](../docs/data-dictionary.md) | One definition per field, so two dashboards never disagree | Week 2 |

**Principles.** The PMO proposes; the right person decides. No number reaches leadership without a source. Each template replaces something, never adds to it.

Files 02 and 03 are generated from `pmo/operating.py`, and a test fails if they drift, so the playbook and the dashboard always apply the same rules.
