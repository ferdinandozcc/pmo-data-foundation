# Onboarding a client team

Week 0, before any run. Nothing reads the client's Jira until every box is ticked.

## Agreement

- [ ] A data processing agreement signed with the client, naming what is read, where it is processed, how long it is kept and how it is deleted.
- [ ] The model provider's terms checked with the client: no training on their data, and the region where it is processed.
- [ ] A sponsor on the client side who decides continue, change or stop at the end of week 4.
- [ ] A data protection contact on the client side who can stop the run at any time.

## Access

- [ ] A Jira service account, not a person's account, with Browse Projects on the projects in the client file and nothing else.
- [ ] An API token for that account, stored as a repository secret (`JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`). Never in the client file, never in a log. The loader refuses a client file that contains one.
- [ ] Confluence only if the client wants packs published there, with a space-scoped account that can write to one page tree.
- [ ] A private repository per client, so their ledger, packs and issues are not visible to anyone else.

## What is read, and what never is

| Read | Never read |
|---|---|
| Issue key, summary, type, status and the date it last changed category, created and resolved dates, labels, parent epic, story points. The exact list is `FIELDS` in [`connectors/jira.py`](../../connectors/jira.py) | Assignee, reporter, comments, descriptions, attachments, worklogs, any field with a person's name |

The forecast needs flow, not people. The steering pack is about initiatives, not people. That rule is in
[ADR 0004](../adr/0004-metrics-never-judge-individuals.md), and the client file loader refuses a per-person field.

## Before the first run

- [ ] `clients/<client>.toml` written from `clients/example.toml`, with every number in `[success]` and `[stop]` agreed with the sponsor.
- [ ] The repository variable `PMO_CLIENT` set to the client file's name.
- [ ] Baseline measured: how many hours a week the team spends on the status report today, and how decisions about slipping work are made today.
- [ ] One dry run: `PMO_SOURCE=jira python early_warning.py --dry-run` reads their Jira and prints what it would raise, without opening an issue.

## At the end

- [ ] Ledger summary against the criteria, shared with the sponsor.
- [ ] If the client stops: token revoked, service account removed, data deleted as the agreement says, and the deletion confirmed in writing.
