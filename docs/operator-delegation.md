# Decisions delegated to Claude and Codex together

## Joshua's words

On 2026-11-25 (UTC), in the coordinator session ("PR priority"), Joshua said:

> for anything that you think needs my attention, get codex's opinion through the cli. If you both agree on something, I give my approval upfront. If you two disagree after an exchange or it absolutely needs me, save it for the morning. Otherwise, let it go through, I trust the combined judgement of you and codex

He chose the route the same night: install the Codex CLI (`npm install -g @openai/codex`, codex-cli 0.172.0) and ask it with `codex exec` in its read-only sandbox.

## How a decision goes through

1. The coordinator writes the question with what it would decide and why, then asks Codex by `codex exec -s read-only`, with the repository open read-only so Codex checks the claims itself.
2. If both agree, the decision goes through on his upfront approval and is logged below, with the date, the question, Claude's position, Codex's answer and what was done.
3. If they disagree, they get one exchange. If they still disagree, the item waits for him in the morning list below.
4. A decision recorded elsewhere (ledger, plan, PR) cites this file and the log row. That record says the decision was delegated, so no one reads it as his own words on that item.

## What still waits for him

Reading "it absolutely needs me", these stay his whatever Claude and Codex agree:

- secrets, tokens and credentials; settings of his accounts, GitHub Apps and repositories; anything only his own GitHub or vendor login can do (for example, suspending the Qodo App);
- spending beyond a cap he has already set;
- merging a PR on which a rule A1 to A6 fires, which AGENTS.md keeps his "however clean its reviews";
- contact with people outside this repository, and publishing anything outside it;
- anything Claude's or Codex's own safety rules forbid.

## Log

| When (UTC) | Question | Claude | Codex | Done |
| --- | --- | --- | --- | --- |

## For the morning

| Item | Why it waits |
| --- | --- |
