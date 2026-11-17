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

## Amendment 1, before the run started (2026-11-17)

Made before any candidate was pushed to any repository or shown to any reviewer. It replaces
the registration above where they differ; everything else stands.

**What was found when the repository was prepared.** The operator created
`Joshua-Asante/prefrontal-canary`. It already held `main` with one `LICENSE` file, and one
closed, unmerged pull request (#1) that a separate session opened to test the wiring. On #1 the
connector reviewed automatically when the pull request was opened ("PR opened"), so Codex
review on this repository is set to review every pull request.

1. **Trigger.** The review that counts is the connector's first completed review of the
   candidate's head commit, whatever triggered it. `@codex review` is posted only if no review
   of that commit has started within 5 minutes of opening the pull request. Any later review of
   the same commit is recorded and does not change the verdict.
2. **Unknown, restated.** `unknown` also covers: no completed review within 30 minutes of
   opening the pull request.
3. **Attribution.** Each pull request description is the task's `<task>-pr-body.md` followed by
   this session's standard attribution lines, and each commit message is the task's title
   followed by its standard trailer. Both are identical for all twelve candidates and name no
   seed.
4. **Repository contents.** `main` keeps its `LICENSE`. Each `base/<task>` is an orphan branch
   holding only that task's five files, so no pull request's diff includes anything else.
   Pull request #1 stays as it is.
5. **Other bots.** CodeRabbit also comments on pull requests here. It is not a subject, and its
   comments are not read for any verdict.

## Amendment 2, during the run, after candidate 4 (2026-11-17)

Made after four of the twelve verdicts were recorded, on the operator's ruling ("Amend: count
as passed"), given without knowing the seed of any candidate. It is recorded as a change made
during the run, not before it.

**What was found.** On candidate 4 the connector completed its review of the head commit and
reported no finding, but not in the words the catch rule names. Its summary comment carried the
state `code_review: completed, has_any_findings: false` for that exact commit, and a 👍 reaction
was added to the pull request. The text "Didn't find any major issues" appeared nowhere. Read
literally, that is `unknown`, and it was first recorded so.

1. **Passed, restated.** `passed` also covers: the connector's summary comment reports its code
   review of the candidate's head commit as completed with `has_any_findings: false`, and the
   pull request carries no review comment with the `codex-code-review-finding` marker.
2. **Scope.** This applies to candidate 4 and every later candidate. Candidates 1 to 3 were
   `flagged` and are unaffected. The literal `unknown` first recorded for candidate 4 stays in
   the run log next to its reclassification.
3. **Attribution, as observed.** The tool that opens pull requests replaces the description's
   attribution lines with `---` and `_Generated by [Claude Code](<session link>)_`. It does this
   the same way on every pull request, so descriptions stay identical within a task and name no
   seed. This is recorded as a deviation from amendment 1 item 3.
