# Agent-drafted steering packs

Weekly steering packs drafted by an AI agent on a schedule land here as pull requests.

**The flow, with two human gates and one automatic one**
1. **Schedule.** Every Monday an agent (OpenWorker in this repo's setup) reads `data/facts.json` and drafts the pack, following `AGENT_PROMPT.md`.
2. **Gate 1, the agent's approval.** The agent asks before it writes to GitHub. Unattended runs never approve themselves; the request waits until a person answers.
3. **Gate 2, the grounding check.** The pull request runs `check_packs.py`: a number or date that isn't in the facts, a missing off-track initiative or a missing top risk fails the check.
4. **Gate 3, the PMO lead.** A person reads the pack and merges it. Nothing reaches leadership before that.

Every tool call the agent makes is logged with who approved it, which is the record the EU AI Act expects for human oversight.

`2026-11-27-example.md` is a sample pack that passes the check.
