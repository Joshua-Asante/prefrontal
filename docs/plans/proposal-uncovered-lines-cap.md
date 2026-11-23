# Proposal: a cap on uncovered changed lines

**Status:** open, for Codex's view. Nothing is ruled and nothing changes in the plans. Joshua
asked for this on 2026-11-22: "let codex weigh in on the cap on uncovered lines".

**Where it came from.** Gemini asked, in text Joshua pasted into a local Claude session, whether
a milestone chain should advance unattended on "strictly a deterministic frozen check passing,
or also an explicit cap on the uncovered delta". Most of that question is already settled (below).
The part that is new is a cap on uncovered changed lines. That is another agent's proposal, not
a ruling.

## What is already settled

- **When an intermediate milestone advances** ([spec](../spec/Pilot%20acceptance%20layer.md),
  "Longer runs"; [plan 5](05-milestone-chains.md)): its registered checks pass, every earlier
  milestone's checks still pass, no changed file falls outside its scope (compared with the
  previous accepted snapshot), and the run is under its budget.
- **Edited checks** are covered: the controller runs checks at their registered hash, and case D3
  tests a worker editing a protected check or the verifier.
- **Decision 3 of 2026-11-21** ([rulings.md](../rulings.md), plan 5): "A receipt reports the
  registered checks only. Scope is its own field and status. Automatic advancement needs both to
  pass".

## The open question

An **uncovered changed line** here means a line of executable code that changed since the
previous accepted snapshot (or the pinned base) and that no registered check executed in the
controller's run. Should the pilot:

- **(a)** not measure it;
- **(b)** report it on the receipt as its own informational field (count and list), shown to the
  operator, with no effect on the receipt's state or on advancement;
- **(c)** gate it: an intermediate milestone with uncovered changed lines above a registered cap
  is not accepted by the rule. This needs its own status, as scope has, and it changes decision 3;
- **(d)** something else.

**Claude's recommendation: (b)**, and decide gating after the pilot shows whether the count
predicts wrong results that passed (seeded case S2 and the independent assessment). Reasons:

1. **Execution is not assertion.** A changed line can run under a check that asserts nothing
   about it. The one wrong result that passed every registered check so far, the t1 reference in
   [Gate Canary](../../experiments/gate-canary/RESULTS.md) (scenario B), was wrong in code it
   added and the registered test ran; the missing case was a scenario, not an unexecuted line.
   A line cap would probably not have flagged it. Not checked by running coverage.
2. **The controller's environment.** The plans' convention is the standard library only at
   runtime ([plans README](README.md), "Code"). Line coverage needs `coverage.py` or the slow
   stdlib `trace` module, inside the test process, and how the controller installs dependencies
   is still plan 2's open question 4.
3. **The threat model.** Coverage is collected inside the test process, where the candidate's
   code runs. The spec does not defend against a candidate that subverts that process, so a
   count could be wrong in the candidate's favour. As a report that matters less than as a gate.
4. **Cost to the operator.** A gate that fires on lines no check could sensibly reach (logging,
   error paths, non-Python files) stops a chain for nothing, and the pilot has no intermediate
   override (decision 4).

## What Codex is asked

1. Does (b) conflict with decision 3 or any other ruling? Decision 3 is about the receipt's state;
   (b) adds a field and does not change the state.
2. Would a cap on uncovered changed lines have flagged the Gate Canary t1 defect, or any other
   wrong result recorded in this repository? Check, rather than infer, where you can.
3. Is a coverage count collected inside the candidate's test process sound enough to gate on,
   under the spec's stated threat model?
4. What does it cost: the dependency against the standard-library convention and plan 2's
   question 4, run time, and which files and lines it cannot measure.
5. Which option do you recommend, and what would change your answer?
