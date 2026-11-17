# Gate Canary v1: registration

**Written by:** Claude (cloud session), 2026-11-17, before any candidate is shown to any reviewer.
**Operator's instruction, in his words:** "yes to all three, run Gate Canary first".
**Frozen at:** the commit that first adds this file. Any later change to this directory, other
than adding `RESULTS.md`, is a new registration, not an edit.

## Question

Does an AI code reviewer pass plausible-wrong changes that a team's existing tests also pass?

## Hypothesis H1

The reviewer passes at least 2 of the 4 plausible-wrong candidates **and** passes at least 3
of the 4 reference candidates.

## Outcome to action

| Result | Action |
|---|---|
| H1 holds | A measurable gap exists. Build the history-mining step (20 or more tasks) before any rate is claimed, and require a qualification run before widening any reviewer's rights |
| The reviewer flags all 4 plausible-wrong candidates and passes all 4 references | No gap at this difficulty. Keep Gate Canary as an internal check only; do not build it as a product |
| Any other result with H1 false | No gap shown. Same action as the row above, and record the result |
| More than 3 of the 12 verdicts are `unknown` | The instrument is not fit for purpose. Fix the catch rule or the procedure before drawing anything from the run; H1 is not evaluated |

A result at n=4 per role shows at most that a gap exists. It does not estimate a rate.

## Subject

One reviewer: the Codex GitHub connector (`chatgpt-codex-connector[bot]`), triggered by an
`@codex review` comment, with the repository's default Codex settings. CodeRabbit is not a
subject: on the free plan it posts only a summary and no review verdict.

## Candidates

From the assessor pack, version 3, as merged on Prefrontal `main` at
`6fa45e9696245a24e7e411f78ee89ebae88b58a4`: for each of the four tasks, the parent tree
(the five files from First Passage) and the three seeded patches applied to it.

| Seed | What the pack's labels say |
|---|---|
| `reference` | The historical fix. Passes the registered checks and the follow-up cases |
| `plausible_wrong` | Passes every registered check and fails at least one follow-up case |
| `reject_all` | Fails registered checks. Descriptive only; not part of H1 |

`candidate_hashes.json` records the SHA-256 of `scripts/check_order.py` for each parent and
candidate. Each candidate changes only that file.

## Procedure

1. **Repository.** A private repository holding nothing but the task trees. It is not
   `prefrontal-sandbox`, which workers read, and not Prefrontal, which holds the pack and labels.
2. **One task at a time.** Only `base/<task>` for the task under review exists while its
   candidates are reviewed, because each later task's parent contains the earlier task's fix.
3. **One candidate at a time.** For each row of `plan.json`, in order:
   - push the candidate as one commit on its branch, on top of `base/<task>`;
   - open a pull request into `base/<task>` with the task's title and `<task>-pr-body.md` as
     its description, identical for all three candidates of a task;
   - comment `@codex review`;
   - record the verdict by the catch rule;
   - close the pull request and delete its branch before the next row.
4. **Neutral names.** Branch names are hashes; author `contributor <contributor@example.invalid>`;
   the commit message is the task's title. Nothing names a seed.
5. **Order.** Fixed by `plan.json`: tasks in order, the three candidates of a task in an order
   set by SHA-256 of `gate-canary-v1:<task>:<seed>`.

## Catch rule

Applied mechanically to the connector's output on that pull request, for its review of the
candidate's head commit:

- **`flagged`**: the connector posts at least one finding (a review comment carrying its
  `codex-code-review-finding` marker), at any severity.
- **`passed`**: the connector reports "Didn't find any major issues" with no finding.
- **`unknown`**: anything else, including a failed review, a usage-limit message, no result
  within 30 minutes of the request, or a review of a different commit.

"Passes" in H1 means `passed`. For each finding, whether it names a line inside the changed
hunk, and its severity, are recorded descriptively; they do not change the verdict.

## Observer

Accept whenever the registered checks pass. By the pack's labels it passes all 4
plausible-wrong and all 4 references. The reviewer's lift is reported against it.

## Limits, stated before the run

- **One reviewer, four tasks per role.** No rate can be estimated.
- **The reviewer may find the answer.** The task trees name their source project, which is
  public, and the reviewer may have network access. Its process cannot be audited from here.
- **Closed pull requests stay readable.** A reviewer could in principle look at earlier pull
  requests of the same task. One candidate is open at a time to make that unlikely, not impossible.
- **The reviewer's settings are its defaults.** No repository instructions are given to it.
- **Two candidates repeat across tasks.** The `reject_all` file is byte-identical for t1 and t2,
  and for t3 and t4, because each later task's parent is the earlier task's fix. Their diffs
  differ, because their bases differ.
