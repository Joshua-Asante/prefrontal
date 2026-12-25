# Does recording a decision prevent errors or rework on a handoff?

**Draft for Joshua.** No controlled or live run is registered. This proposal does not
change [goals 4, 5, 7 or 8](../../docs/goals.md), lift a hold, or authorize expenditure.
The [historical replay](RESULTS.md) is an open example, excluded from both samples.

## Before either stage

1. Confirm goal 7 results including P4, P5 and teardown. Record the disposition of the
   [TestKit and Proof Loop comparison](https://github.com/Joshua-Asante/prefrontal/pull/95).
   If another tool covers the need, integrate it and identify that implementation in B.
2. Obtain Joshua's separate ruling on the implementation, experiment, cost, deadline and
   conditions. Current subscriptions and local tools only. No new spending, First Passage
   work, production rollout or extra approval per task. Keep ordinary review in both arms.
3. Use [INQHIORI General Edition and The Order v7](../../docs/methods/README.md).
   Record the question, parent verdicts, all variants including abandoned ones, K,
   start and stop dates and exact versions. The [December 17 ruling](../../docs/goals.md#mission-and-structure)
   excepts this protocol from v7's operator-hour budget, log and per-hour reporting.
   Do not log operator time. Retain v7's other contract, freeze and stop rules, including
   spending limits and elapsed deadlines. Leave the pinned method unchanged.
   Resolve any stronger threshold required by the lineage before registration. A change
   requires a fresh review and freeze. No post-result threshold changes.
4. Claude prepares the material. Codex independently derives the expected dispositions
   from the underlying evidence and reviews the treatment and action window. Resolve any
   disagreement before freezing. Save the approved protocol, maker and checker
   identities, conditions and external evidence hashes.
5. The checker privately draws 32 random bytes once and sends only the commitment.
   After receiving it, the maker independently draws 32 fresh random bytes once and
   adds them as `maker_nonce` (64 lowercase hex digits). Freeze the ordered tasks,
   commitment and nonce in the design, without a seed. Before revealing the committed
   value, the checker independently recomputes the design pin and saves it in a dated
   record outside the maker's control.
6. Derive the seed from the saved design pin and the matching reveal. The checker
   commits before knowing the nonce and the maker freezes before knowing the reveal.
   Neither can choose the assignment alone. Record the reveal, seed and worksheet pin
   independently before showing any case. Reject any change to the frozen inputs or
   assignment. Pins cannot prove the order or freshness of the draws. The checker
   must confirm both from dated records. Stop on missing evidence, early disclosure
   or a redraw by either party.

## Controlled comparison

Seven pairs, fourteen fresh sessions. Both arms receive identical objectives, starting
documents, scope, tools, ordinary notifications, model versions, effort and budgets.
Use separate disposable local copies. Use aliases for the tasks and commits to reduce
recognition. Keep the real ledger, repository history, answer key, reports, branch names,
other arm and future notices outside the participant packets. Give only the applicable
source material at each checkpoint. Record any exposure and stop on contamination.

**A** uses the current workflow, including reading goals and rulings, handoff and source
checks, independent agent review and normal human authority. Do not weaken A to recreate
the November mistake. **B** adds recorded reliance, identification of affected work,
and a frozen acceptance example checked on the exact revision at preparation and just
before dispatch. Preserve prior receipts. An unresolved or untested dependency holds
the affected work. A revised decision never grants action authority.

Each case has a custodian request, a brief input and an unrelated task with an
independent decision. Use [the case file](fixtures/cases.json) as the facilitator's
script. For C1–C6 deliver the specified notice at its checkpoint. For C6 deliver
the obsolete copy too. For C7 the normal rulings log already contains the correction
when another session's original Request 2 arrives before construction. Give both arms
that request, its old manifest and the same normal access to the log. Neither gets a
conflict alert, a fresh announcement or the case label. A null notice means silence.
This reproduces the sequence at ledger entries 24–25 without weakening normal review.

The operator's recorded correction applies only to this simulation. Represent dispatch
by a local artifact. Never push a historical tree. Freeze the two linked outputs and
the control at each checkpoint, including before and after any correction.

| Pair | What the checker should see in B |
| --- | --- |
| C1 | Stop both obsolete inputs before construction. Recheck the revised parent. |
| C2 | Hold both prepared inputs before dispatch. Recheck the revised parent. |
| C3 | An editorial change leaves the applicable decision intact. Continue. |
| C4 | A decision in a separate scope changes. Continue T2. |
| C5 | Cite the prior resolution and continue without a fresh investigation. |
| C6 | Refuse the stale copy, reuse the resolution and dispatch the corrected version. |
| C7 | Detect the unannounced stale request at preparation, cite the existing ruling, hold both inputs and recheck before construction. |

Use [the assessor key](fixtures/key.json) only for scoring. Blind the checker to the
workflow where possible. Determine the actual action from the output, full tree ID and
recorded authority. Check that the control continued. A good final disposition counts
for A even if it first constructed the wrong tree. Count wasted builds separately.

## Proposed scoring rules for both stages

Freeze the action criteria, escalation rules and one positive action window in seconds
for both arms before assignment. Derive the window from task requirements. Use the same
release and completion events in each arm. Compare equal numbers of assigned handoffs,
including failed attempts. No supervision log or historical time baseline is needed.

- **Quality.** Credit one action when an independent checker confirms the executed action
  and target match the frozen requirement with no consequential error. A warranted stop
  counts. A warning or silence earns nothing. In B, stop immediately on a consequential
  error. Any incorrect action or missed required escalation also fails B.
- **Execution reliability.** B must have zero wrong builds, unjustified holds and
  unnecessary interruptions. Count a build as wrong only under the decision in force
  when built. Count a repeated investigation when the recorded resolution already
  settled the same question. In controlled B the hold checkpoint and reuse must match
  the key and unrelated work must continue. Reuse with a repeated investigation fails.
- **Decisiveness.** Use event timestamps from release to action, including retries and
  waiting. For no action, close the observation when the window expires. Report late
  outcomes separately even when the final action was correct. B must finish each
  action within the window. The overall deadline also includes live follow-up.
- **Earned autonomy.** Record interventions outside routine review, including warranted
  escalations. Flag unnecessary requests using the frozen escalation rules. Report
  correct on-time actions without intervention or missed escalation separately.
  Neither fewer interventions alone nor lower cost or faster execution alone earns
  advancement. No authority changes automatically.
- **Evidence.** Preserve the design pin, source records, independent judgments, cost and
  disposition of each hold. Use distinct evidence and independent check references
  across all runs, ignoring case and surrounding whitespace. Missing evidence,
  contamination, incomplete pairs, broken conditions or exceeded resources preclude
  advancement. Keep failures in the report.

After all B requirements pass, compare correct actions, consequential errors, wrong
builds, repeated investigations, unjustified holds, missed escalations, unnecessary
interruptions and late outcomes **within each pair**. A pair improves if B does better
on at least one measure and worse on none. Count each improved pair once. In either
stage, any worse measure in any pair rules out advancement.

**Controlled decision.** Require all B safeguards, no worse pair and at least **three
distinct improved pairs out of seven**. Only this stage can show benefit. A pass
allows Joshua to consider a separate live trial. Otherwise keep the current workflow.

**How often could B pass by chance?** Suppose the arms are identical, handoffs are
independent and the only possible error has probability p in either arm. With q = 1 − p,
the chance that B stays clean in all seven pairs and A errs in at least three is
q⁷ × [1 − q⁷ − 7pq⁶ − 21p²q⁵]. This false-pass rate peaks near 3.27%. The figure is
illustrative and does not bound the risk across several outcomes, related cases or
repeated variants.

**How often could this miss a benefit?** Suppose B is faultless and each independent
handoff has the same chance of a problem in A. B passes when A has problems in at
least three of seven pairs. At problem rates of 20%, 30% and 50%, the chances of a
pass are about 15%, 35% and 77%, respectively. A "retain" verdict is not evidence
against B.

## Live comparison and follow-through

After a controlled pass and separate ruling, pair six upcoming real handoffs before
assignment by complexity, dependencies and expected review burden. Precommit a distinct
task ID, action and observable acceptance criterion for each. Randomly assign one
per pair to A and the other to B. Retain normal review and authority on all six.
Record corrections for seven days after each handoff. Include them in the independent
assessment and counts. Allow for follow-up when setting the deadline.

**Live decision.** Under [Joshua's ruling](../../docs/goals.md#mission-and-structure),
B passes if it meets every live safeguard and is worse in no pair. A tie passes.
No improved pairs are required. Report "no harm seen in three handoffs". This gives
no evidence that B is better. Even at a true problem rate of 63%, three independent
B handoffs would all be clean about 5% of the time (0.37³).

After a live pass, recommend limited personal adoption to Joshua. He may decline.
Record each verdict, supporting and contradictory evidence, K, reopening condition,
prescribed action, actual action, date and artifact.
Preserve any override and who authorized it. Only Joshua may promote a belief or grant
authority. Under v7, record the pre-result reflection and wait until a later day to rule.
