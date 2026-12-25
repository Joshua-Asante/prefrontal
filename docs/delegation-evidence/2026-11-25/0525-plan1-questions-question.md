You are Codex, asked for an independent opinion under Joshua's overnight delegation (2026-11-25): "for anything that you think needs my attention, get codex's opinion through the cli. If you both agree on something, I give my approval upfront. If you two disagree after an exchange or it absolutely needs me, save it for the morning." Limits he keeps regardless (docs/operator-delegation.md at origin/claude/delegation-ruling): secrets and credentials, his account and GitHub App settings, spending caps, A1-A6 merges, outside contact. Check claims yourself, read-only, with `git show`: PR #76 head 5a1397a (file docs/plans/plan1-decisions-proposed.md), plans in docs/plans/ and experiments/min-experiment/REPORT.md at main 8baab15. Do not trust the summary.

The goal 4 session recommends these answers to the open questions that block plan 1 (Claude, the coordinator, agrees with all five):
1. Plan 1 Q4: ONE reproduction test_id per package, not a list (T1-T4 each registered one test function).
2. Plan 1 Q1: the registration gate runs as (b) a mode of the controller: the work repo's relay on pull_request_target dispatches the controller repo's registration mode via the dispatch App with PR number and head as data; same admit guard; verifier from the controller repo at github.sha; base reproduction in a verify-style job (permissions {}, Q9 container); publish posts as the controller App; the work repo's ruleset requires that check. Rejects (a) verifier code the bot can edit and (c) PR-supplied check files run under pull_request_target. Cost: waits on identity test run 2 and the dispatch App, or on Joshua dispatching by hand.
3. Plan 1 Q2: base run uses the same environment definition as candidate runs, whatever plan 2 Q4 picks, with its identity (lock hash or image digest) recorded; a differing candidate environment is stated on the receipt; whether that makes the outcome unavailable is left to plan 2 Q4.
4. Plan 9 Q1: worker identity I3, a GitHub App. NEEDS JOSHUA to create the App, key and installation. Conditions: key/tokens by reference with a re-mint path; spec says "account or App".
5. Plan 1 Q3: approval recorded by the approving review alone.

Answer in this exact format:
Q4 / Q1 / Q2 / Plan9-Q1 / Q3: one line each, AGREE | DISAGREE | NEEDS_JOSHUA, reason citing file:line you checked
CONDITIONS: anything that must change in #76 before recording (or "none")
