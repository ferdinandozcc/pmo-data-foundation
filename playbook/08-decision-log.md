# Decision log

A decision isn't finished when it's made. It's finished when its actions close. A decision that nobody wrote down gets made again next month, usually by someone else.

**What gets recorded.** One entry per forum decision, in `docs/decisions/log.json`:

| Field | Why it's there |
|---|---|
| Question | What the forum was asked, in one sentence |
| Options | The options from the decision memo, unchanged |
| Chosen, and why | Which option, and the reason in one or two sentences |
| Decided by | The role that decided, usually the CPTO chairing the forum |
| Review date and trigger | When to look again, and what would reopen it before then |
| Actions | Each with an owner (a role) and a due date |

**How an entry gets in.** The PMO lead writes it the same day, as a pull request. The person who decided reviews it, so the record says what they decided, not what the PMO heard. CI checks that the choice is one of the memo's options, that the reasons quote no number the memo doesn't contain, and that every action has an owner and a date.

**How it is used.** The forum opens with overdue actions and decisions due for review, before anything new. The Decisions tab on the dashboard lists them in that order, and the Portfolio tab shows the count. An action is closed by adding its done date in a pull request.

**If the forum doesn't follow the memo.** That's allowed. The forum decides. The reason goes in "why", so the next memo can learn from it.
