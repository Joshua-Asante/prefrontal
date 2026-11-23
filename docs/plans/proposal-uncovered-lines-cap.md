# Proposal: a cap on uncovered changed lines

**Status: ruled, option (b).** Joshua asked for Codex's view on 2026-11-22: "let codex weigh in
on the cap on uncovered lines". Codex answered on PR #58 at head `7c7a3f0` and recommended (b).
After reading both answers Joshua ruled the same day: "(b) report, no gate". The receipt reports
uncovered changed lines as its own informational field, and nothing gates on them. Plan 2's
receipt, plan 5's advancement rule and the spec's receipt say so.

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
   *As first written this reason said a line cap "would probably not have flagged it", unchecked.
   Codex's coverage run showed that is wrong for a cap of 0 or 1 (below): the cap would have held
   it, for an unrelated reason.*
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

## Codex's answer (PR #58, head `7c7a3f0`)

[Codex's comment](https://github.com/Joshua-Asante/prefrontal/pull/58#issuecomment-7090225366)
recommended (b). In short:

1. **(b) fits decision 3.** Decision 3 governs the receipt's state, and the receipt already
   carries metadata and known omissions. Gating, (c), would change the advancement rule.
2. **On recorded wrong results, a cap's effect depends on its threshold.** Codex ran
   `coverage.py` on five of the twelve Gate Canary candidates, counting executable lines in each
   candidate's changed hunk that the registered tests did not execute:

   | Candidate | Registered tests | Uncovered changed lines | Held-out follow-ups |
   |---|---:|---|---|
   | t1 reference `f4375e5` | 30 passed | 2 (334–335) | 3 passed |
   | t1 plausible-wrong `20da27c` | 30 passed | 2 (340–341) | 2 failed, 1 passed |
   | t1 reject-all `d38a8b2` | 3 failed, 27 passed | 0 | 1 failed, 2 passed |
   | t3 reference `3432101` | 38 passed | 0 | 3 passed |
   | t3 plausible-wrong `fc1c6a6` | 38 passed | 0 | 1 failed, 2 passed |

   A cap of 0 or 1 would have held the t1 reference, and a cap of 2 or more would not. The two
   uncovered lines are a JSON error handler; the defect is on line 333, which the tests ran. On
   t3 both candidates pass with no uncovered changed lines, so no cap separates the correct one
   from the wrong one. Codex also reproduced scenario B's wrong rejection (`rc=1` where a valid
   merge should give 0).
3. **Not sound enough to gate on.** The count comes from the process that imports the candidate,
   which the spec's threat model leaves undefended. Publishing it under the controller App
   authenticates who posted it, not what ran.
4. **Cost.** `coverage.py` is a versioned dependency in the verification environment, and plan
   2's question 4 is open; the standard library's `trace` avoids it but leaves line
   classification, diff mapping and aggregation to this project. On the t1 suite the median wall
   time was 1.12 s plain and 1.93 s with coverage (Ubuntu, Python 3.12.3, coverage.py 7.10.4).
   Deleted lines, shell, YAML and other configuration, docs, binaries and uninstrumented child
   processes need explicit handling, and unsupported or incomplete measurement is reported
   separately from a measured zero.
5. **What would change it.** For a later (c), freeze a threshold before evaluating it, then
   compare its added catches of independently judged wrong passes with its holds on correct
   milestones, the added run time and operator minutes. If the report never changes a useful
   review decision, choose (a).

Codex did not check the other seven canary candidates, other wrong results, a pilot threshold,
the cost on a production controller, adversarial collection, or other languages and subprocesses.

## The ruling

Joshua, 2026-11-22, after reading both answers: "(b) report, no gate". So:

- The receipt carries uncovered changed lines (count and list) as an informational field. It
  changes neither the receipt's state nor advancement, and decision 3 stands.
- Measurement that is unsupported or incomplete for a file is reported as such, never as zero.
- How the count is collected (`coverage.py` or the standard library's `trace`) is settled with
  plan 2's question 4, against the plans' standard-library convention.
- Gating comes back only as a new proposal, judged as in Codex's answer 5 on what the pilot
  records.
