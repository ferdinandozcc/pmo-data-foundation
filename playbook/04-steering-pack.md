# Steering pack template

One page for each portfolio review. The PMO drafts it from the data; a person approves it before it is sent. Every number and date must exist in the facts the pack was built from, and the build fails if one does not.

```
# Steering pack, sprint <n>, <date>

## Decisions needed (top of the page, at most three)
1. <decision>, options A / B / C with their cost, PMO recommendation: <option>, owner: <name>

## Delivery
- Predictability: <x>% of committed points delivered, last sprint; <y>% over six sprints
- Off track: <initiative>, 85% date <date> against target <date>, cause <one line>
- At risk: <initiative>, chance of target <z>%

## Capacity
- Strategic share <a>% against the agreed <b>%; the gap is <support | tech debt | unplanned>

## Risks and dependencies
- Top RAID item: <id>, <description>, owner <name>, due <date>
- Dependency landing late: <provider> lands <date>, <consumer> needs it <date>

## Customers
- Go-lives that move: <insurer>, <weeks> weeks, account owner informed <yes | no>

## Actions from last review
| Action | Owner | Due | Status |
```

**Rules.** Decisions first. No adjective without a number. Every red item has an owner and a date. If nothing needs deciding, the review is cancelled and the pack is sent as a note.
