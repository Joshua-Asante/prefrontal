# Goal 5 user search: combined proposal

**Ruled 2026-11-24:** Joshua answered "Accept combined". The text below is what he accepted,
unchanged; [PLAN.md](PLAN.md) applies it.

Claude's combination of Codex's and Gemini's reviews of PR #59 (`8ef4fe4`).

**Decision needed:** accept J1–J8 or change any line. On a yes, Claude amends `PLAN.md` in
PR #59, records your words in `docs/rulings.md` and gets Codex's review of the new head.

**Both reviewers agree (Claude checked each claim)**
- Review and a second session's own-route check made the catches. The hooks made none.
- "Nothing leaves their machine" overclaims. Hooks feed the model context, skills run
  `git fetch`, the hooks fail open, and `pr.merge` encodes Prefrontal's rule.
- A new hosted repository is an outward act, so it is Joshua's.
- The stop rule has gaps. A yes that never starts freezes the cap, and a late run hits the
  cutoff.

**They differ on question 2.** Codex would have you rule that a named kit version counts;
Gemini would amend goal 5. Recommended: amend it by a ruling, as goals.md requires for any
done-check change.

| # | Combined recommendation |
| --- | --- |
| J1 | Process kit now: rulings read first, frozen registrations, review by another agent by another route; hooks optional. The done check names the kit version |
| J2 | Claude stages the kit by PR here. Joshua creates the kit repository, picks the licence and publishes |
| J3 | Joshua, by individual replies or introductions. Add GitHub issues and Discussions of agent tools |
| J4 | Several agents, time lost, a repository they control, a handoff coming. A post or an introduction suffices; Joshua confirms the rest privately. Tool authors are peers |
| J5 | A paraphrase is enough. The user approves the summary, its audience and retention before it enters Git or Claude's context |
| J6 | Asks stop at 10 or 8 weeks; started runs finish; no start within a week counts as a drop. One report, zero catches included, meets the minimum: it shows use, not demand |
| J7 | Only those meeting J4 |
| J8 | Yes: Claude drafts, Joshua sends |

<details>
<summary>Evidence Claude checked, and what it did not check</summary>

- Hooks feed context to the model: `scripts/guard_operator_acts.py` line 965 and
  `scripts/guard_shell_command.py` line 935 (`additionalContext`).
- Fail open: `guard_operator_acts.py` lines 960 to 961 ("fail-open: a broken hook must not block
  unrelated work"); `guard_shell_command.py` lines 946 to 949 return 0 on unreadable input.
- `pr.merge` passes: `guard_operator_acts.py` line 151.
- Wiring: the shell guard is on Bash only, and the operator-acts guard is on Bash and PowerShell
  (`.claude/settings.json` lines 31 to 51).
- `git fetch`: `.claude/skills/handoff-verify/SKILL.md` line 17 and
  `.claude/skills/verify-source/SKILL.md` line 18.
- "A record, not Attention": `docs/spec/Prefrontal.md` line 38 (Gemini's question 2).
- Codex reports reading the public sources; Gemini did not open them.
- Gemini's added channels, Hacker News and r/ClaudeAI, were not checked by anyone and are left
  out of J3.
- J3 and J4 drop Gemini's "public or invite-only" choice and its 2-week activity floor. J6 keeps
  Codex's 10 asks rather than Gemini's 10 to 15, following the earlier practice of siding with
  Codex where they disagree.
- For the plan's amendment, from Codex: pin the reviewed release, ship `_shell_tokens.py`, and
  give steps to disable the hooks and restore settings, with the stale-context slice to come
  once it is built. From Gemini: ship the secret-read deny rules, set `pr.merge` to ask by
  default, and give Joshua post-publication support and wrap-up messages.
- Not checked: the reviewers' PLAN.md line numbers, and Signum's repository name.

</details>
