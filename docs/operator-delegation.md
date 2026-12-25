# Decisions delegated to Claude and Codex on the night of 2026-11-25

**Ended. This is a record, not permission.** The delegation covered that night only. Agreement between Claude and Codex approves nothing now: a decision that needs Joshua goes to Joshua.

## The limit of 2026-12-24

A Claude session reviewing the older open PRs put a plan to Joshua. Its line on this file's PR (#74) read: "Finish as a record of that night only, not standing permission. That would settle Codex's open security finding." It ended "Do you approve this plan for the seven older PRs?" He answered:

> Approve the plan

The five decisions in the log stay as a record of what was agreed that night. This limit neither confirms nor reverses them. Three have a later status: goal 2's F1–F11 (05:10) were covered by his own "Approve the freeze" on 2026-12-18, plan 1's answers (05:25) are in PR #76, closed as deferred on 2026-12-24, and the milestone point (04:40) was never applied, so PR #47 still marks it as pending his confirmation.

## Joshua's words

On 2026-11-25 (UTC), in the coordinator session ("PR priority"), Joshua said:

> for anything that you think needs my attention, get codex's opinion through the cli. If you both agree on something, I give my approval upfront. If you two disagree after an exchange or it absolutely needs me, save it for the morning. Otherwise, let it go through, I trust the combined judgement of you and codex

He chose the route the same night: install the Codex CLI (`npm install -g @openai/codex`, codex-cli 0.172.0) and ask it with `codex exec` in its read-only sandbox.

## How a decision went through

These steps applied that night only.

1. The coordinator writes the question with what it would decide and why, then asks Codex by `codex exec -s read-only`, with the repository open read-only so Codex checks the claims itself. The question asks for the derivation of every chosen number (the worst planned case, what the margin buys, what happens at the limit), not only whether it is safe.
2. The question and Codex's answer, exactly as the CLI wrote it with `-o`, are committed under `docs/delegation-evidence/<date>/` and named in the log row. The run keeps Codex's own session log (no `--ephemeral`), and the evidence names that log's file under `~/.codex/sessions/`, so Joshua can compare the committed answer with what the Codex process recorded.
3. If both agree, the decision goes through on his upfront approval and is logged below, with the date, the question, Claude's position, Codex's answer and what was done.
4. If they disagree, they get one exchange. If they still disagree, the item waits for him in the morning list below.
5. A decision recorded elsewhere (ledger, plan, PR) cites this file and the log row. That record says the decision was delegated, so no one reads it as his own words on that item.

## What still waited for him

Reading "it absolutely needs me", these stayed his whatever Claude and Codex agreed:

- secrets, tokens and credentials; settings of his accounts, GitHub Apps and repositories; anything only his own GitHub or vendor login can do (for example, suspending the Qodo App);
- spending beyond a cap he has already set;
- merging a PR on which a rule A1 to A6 fires, which AGENTS.md keeps his "however clean its reviews";
- contact with people outside this repository, and publishing anything outside it;
- anything Claude's or Codex's own safety rules forbid.

## What does not bind a row to Codex

This weakness is why the record grants nothing: a row below is evidence of what the coordinator wrote, not proof of what Codex said.

Codex's security review of PR #74 (head `587bd8a`) found that nothing tied a "Codex agreed" cell to Codex's actual output: the coordinator runs the CLI and writes every cell, so a compromised coordinator could forge the second approval. The evidence files and Codex's session log narrow this; they do not close it. All agents run as one Windows user (AGENTS.md, Isolation), so an agent that can write the evidence can also write a session log. The one route with an identity GitHub authenticates is Codex answering on a PR as `chatgpt-codex-connector`. The first five rows below were run with `--ephemeral`, so no Codex session log exists for them: their evidence is the coordinator's copy of the `-o` output only.

## Log

| When (UTC) | Question | Claude | Codex | Done |
| --- | --- | --- | --- | --- |
| 2026-11-25 04:40 | Confirm plan 2's milestone point (relay forwards the client's milestone or an empty one; `admit` resolves it at `intake_at` with the App token, as admission check 5 does), which PR #47 marks "pending Joshua's confirmation" | Confirm: it follows from the `contents: read` ruling, and resolving on the trusted side is safer than trusting the relay | AGREE, on one condition: plan 2 puts the submission id in `run-name` and `admit`'s first status, but on the two empty-milestone paths that id exists only after `admit` reads the ledger, so early correlation uses `relay_run` and the submission id is attached once resolved (plan 2 lines 144 and 170, checked) | Agreed with Codex's condition. Not applied yet: #47's owner session is archived, see the morning list |
| 2026-11-25 05:00 | Goal 5, J2: the choices in `experiments/user-search/J2-PUBLISH.md` other than the licence and publishing: name `prefrontal-kit`, owner Joshua-Asante, the description, the 17-file set from `kit/` at 78937a1, the import commit naming the full source sha, private before public | Agree to all six; the visibility order is a recommendation for his own publishing step | Agree to 1-3, 5 and 6. On 4, not as-is: `kit/hooks/_shell_tokens.py` lines 5 and 17 name private Prefrontal paths, and two fable-method files adapt `Sahir619/fable-method@88b5cf3`, whose terms must be met. Claude checked both: the upstream repo is public and MIT, so its notice must ship with the copies | Agreed with Codex's conditions: kit 0.1.3 rewords the two paths and adds the MIT notice, J2-PUBLISH.md gets the new sha. Sent to the goal 5 session. The licence, creating the repo, making it public and J3 stay his |
| 2026-11-25 05:10 | Goal 2: decisions F1–F12 and the freeze in `experiments/calibration-registration/FREEZE-PACKAGE.md` (PR #60 at ded4d8e) | F1–F11 as the package recommends; F12 (scoped key, $300 cap) and the freeze wait for him | F1–F11 AGREE; F12 and the freeze AGREE-WAIT. Conditions: "six" becomes "seven" dispatches (FP:54, draft line 259), the fixed late-December claim goes (FP:71–72), F1's wording goes into the draft (line 262), and F6 keeps the draft's rule for turning the control off | F1–F11 agreed with Codex's conditions, sent to the goal 2 session to record in #60 and #64 as delegated |
| 2026-11-25 05:25 | Goal 4: the open questions that block plan 1 (PR #76 at 5a1397a, `docs/plans/plan1-decisions-proposed.md`) | Q4 one test id per package; Q1 the registration gate as a controller mode (b); Q2 the same environment definition as candidates, identity recorded; Q3 the approving review alone; plan 9 Q1 a GitHub App (I3), which needs him | Q4, Q1, Q2 and Q3 AGREE; plan 9 Q1 NEEDS_JOSHUA. Conditions: the gate runs on every PR and push to main and posts on the exact SHA checked; manual dispatch covers demonstrations only; a test that checks two refusals is not proof both fail on base; S3 and S4 mapped correctly (worker isolation, operator minutes per task) | Q1–Q4 agreed with Codex's conditions, sent to the goal 4 session to record in #76 as delegated |
| 2026-11-25 05:50 | After Joshua's "$200 limit" ruling on F12 showed that the $300 figure had been checked for safety and not size: is every other number delegated for goal 2 the right size? | Keep all, unless Codex derives a better value | Keep F3's cap and timeouts and F4–F9, marking F3's three numbers provisional for lack of usage evidence; lower F10's explicit single-cue reporting threshold from 7 of 8 to 5 of 8, which changes what Joshua is shown and neither admission nor the pass mark | Agreed. Sent to the goal 2 session: F10's reporting threshold set to 5 of 8, and a Limits line that F3's numbers rest on no usage evidence |

Evidence for each row, in `docs/delegation-evidence/2026-11-25/` as `<time>-<topic>-question.md` and `<time>-<topic>-codex-answer.md`: 0440 milestone, 0500 j2-kit, 0510 goal2-f1-f12, 0525 plan1-questions, 0550 number-sizing.

## Left for the morning of 2026-11-25

The list as it stood that night. It is not a current to-do list; see [goals.md](goals.md) and [rulings.md](rulings.md) for what is open now.

| Item | Why it waits |
| --- | --- |
| Decide whether delegated approvals must come from Codex on GitHub (`@codex` on a PR, answering as `chatgpt-codex-connector`) instead of the CLI, so the second approval has an identity GitHub authenticates (Codex's security finding on PR #74) | It sets how much his upfront approval trusts the coordinator's copy of Codex's answer |
| Goal 4, plan 9 Q1: worker identity I3 (a GitHub App) is recommended by both; create the worker App, its key and installation, or choose otherwise | Creating GitHub Apps and keys is his |
| Goal 2: F12, create the scoped key with the $200 limit he ruled ("$200 limit", recorded in `docs/rulings.md` by PR #60), set at the provider, and approve the freeze of the whole registration in his own words (PR #60, after #64 merges and the transport check runs with the key) | Credentials and spending caps are his, and the registration requires his own words |
| Goal 5, J2: choose the kit's licence, create `Joshua-Asante/prefrontal-kit` private, check the copy, make it public, using `experiments/user-search/J2-PUBLISH.md` once kit 0.1.3 merges; then J3 contacts | Publishing outside this repository and contacting people are his |
| PR #47: apply the agreed milestone decision (drop "pending Joshua's confirmation" in plans 2 and 3, use `relay_run` for early correlation), update from main, then CI and Codex | Its owner session ("Prefrontal document conciseness assessment") is archived; restoring it was refused by the app's permission check, and another session may not push to its branch without a handoff. Unarchive it, or hand the branch to another session |
| Goal 4: start the proposed session that recommends answers to plan 1's open questions (card "Goal 4: recommend answers to plan 1's open questions") | Starting it directly was refused by the app's permission check; it waits as a card for a click |
