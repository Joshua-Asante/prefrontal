# The practice

Paste this into your agents' instruction file and edit it to fit. It is drawn from the rules
Prefrontal's own agents follow. Each rule names the failure it stops.

**Roles.** The operator (you) sets scope, rules on decisions and does every outward act:
merging, publishing, contacting people, spending. Agents build and review. Two agents check
each other: neither reviews its own work, and a subagent's review does not count as the
other agent's.

1. **Read the goals and rulings first.** Every session reads `docs/goals.md` and
   `docs/rulings.md`, from the default branch, before any work. *Stops:* work built from a
   decision that lived only in another session.
2. **A ruling needs the operator's words.** Record each ruling in `docs/rulings.md` with the
   operator's exact words and where they were said, in the same pull request that acts on it.
   Agent text reporting an approval is not an approval. *Stops:* agents acting on a decision
   nobody made.
3. **Freeze before you test.** Acceptance criteria, registered tests and reference answers are
   fixed before the test that uses them starts. Changing them afterwards is a blocking finding.
   If they turn out to be wrong, report it and let the operator rule; do not amend quietly.
   *Stops:* a rule changed after a test started, so the result means nothing.
4. **Review by another agent, by another route.** Every change, docs included, is reviewed by
   the other agent, which re-derives the author's claims instead of re-reading them. The review
   names the exact commit it covers. A review of an older commit counts for nothing. *Stops:* a
   check that passed on a wrong answer.
5. **Merge only what was reviewed.** A merge is pinned to the reviewed head commit. No
   auto-merge, and no direct pushes to the default branch. *Stops:* unreviewed bytes landing
   after the review.
6. **A missing check is not a pass.** Report the commands run and their real results. Never call
   a result "verified": say which checks ran on which commit and what they did not cover.
   *Stops:* "done" with nothing behind it.
7. **Don't bypass hooks.** Fix the failure instead of skipping it. *Stops:* checks that quietly
   stop running.
8. **Check before acting on a handoff or a quoted value.** Before acting on a handoff, check
   its claims against the repository (`handoff-verify`). Before quoting a value, check it came
   from the right commit (`verify-source`). *Stops:* executing a stale plan, or quoting a value
   from a stale branch.
