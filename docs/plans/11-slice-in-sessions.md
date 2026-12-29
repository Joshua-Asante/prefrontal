# Plan 11: package the stale-context slice and call it from agent sessions

**Status: stage 1 approved to build; stage 2 is not.** Joshua, 2026-12-23: "Approve stage 1", with
the three recommendations under "Decisions" ([goals.md](../goals.md), goal 4). Codex reviewed the
draft at his request before he ruled. It extends the slice in [plan 10](10-stale-context-slice.md),
and changes no goal, done check or fail rule. The trial itself still needs his go-ahead.

## Goal

In a real repository, an agent session sees the current decisions without anyone remembering to
show them, records which ones it relies on, and is stopped at `git push` if its work rests on a
superseded one.

It comes before the trial on one independent codebase, the step Joshua added to goal 4's tracker on
2026-12-18 ("Add the step"). Today
[`attention/`](../../attention/README.md) says "nothing calls it yet", so that trial would mostly
test whether agents remember to type commands.

## What the probes found

Run on 2026-12-23 against `2c4e38c`, on Windows with Python 3.14.3, in throwaway repositories.

| Probe | Result |
| --- | --- |
| Build a package with a `prefrontal` command, installed in its own environment | Works. It is a real `.exe`, which Claude Code's exec-form hooks need on Windows |
| `rerun` from that environment, on a test that passes | **Bug on `main`:** recorded as `failed`. That environment has no pytest, and "No module named pytest" also exits 1 |
| Supersede a decision in the main checkout, then set up a run on it in a git worktree | **Gap on `main`:** accepted, no flag. Each worktree reads its own copy of the ledger |
| Hold a run on commit B because D1 was superseded, then set up a second run on D2 at the same B | `continue`, though nothing was reworked or tested (found by Codex, reproduced by Claude). This is what the 2026-12-18 ruling on holds allows, so tightening it is his decision (3) |
| Four processes appending at once, five trials | At least three writers failed each time. Two of five ledgers were left unreadable |

## Stage 1: enough for the trial

One checkout, one session at a time, Claude Code only. The ledger stays at
`.prefrontal/ledger.jsonl`, as ruled on 2026-12-18. In a linked worktree every command refuses and
the session is told so, instead of silently reading an old copy.

**Hooks.** They do nothing only where both the ledger and its `.head` are absent. If one is missing,
that is a broken ledger, and a push is refused.

| Hook | What it does |
| --- | --- |
| `SessionStart` | Shows the standing decisions with their ids, and the command to record which ones the agent relies on. Repeats after resume, clear and compaction |
| `PreToolUse` on `git`, in Bash and PowerShell | On a push, checks the run at `HEAD` and refuses with a reason the agent can act on. Writes nothing |
| `PostToolUse` on the same | Records `run_dispatched` once the push has succeeded. A push another guard refused leaves no record |

**A push is refused when:**

1. the session recorded nothing, or the set of standing decisions has changed since it last did.
   Being shown the new set is not enough: the agent must record again;
2. a decision the run relied on is no longer standing;
3. a linked example has not passed on that exact commit;
4. an earlier run on the same branch relied on a decision that has since ended, and the work was
   not checked again on this commit. If the successor has linked examples, every one must pass,
   whether or not the new run names that successor. Only if it has none, or no successor stands,
   may the agent record a reassessment with its reason;
5. the push sends anything other than `HEAD`, or the command cannot be read with confidence.

**As built (11E).** Four details the rules above left open:

- The branch in rule 4 is the one a commit was made on, not the one the session started on.
- A run that committed work without recording what it relied on counts as relying on everything it
  was shown. The first live session did exactly that, and its stale commit was otherwise not held.
- Once a push passes the check, later commits on that branch need no second check for the same
  ended decision.
- `init` came with 11D, when there was a first hook to print.

**Records.** What was shown and what was relied on are kept apart, so exposure is never lost:

- `decisions_shown`: the run, its branch and commit, and every decision shown.
- `run_setup`: the ones relied on, as today. If none, `run_no_premise` with a reason. Both count as
  runs, so either can be dispatched; today only `run_setup` can. Since 2026-12-29 a later
  `run_setup` corrects a `run_no_premise` or adds decisions to an earlier `run_setup`; recorded
  reliance is never withdrawn.
- `reassessed`: the run, the ended decision, its successor if any, the exact commit and the agent's
  reason. Receipts call this "reassessed, not tested".

No step asks for approval, which keeps the 2026-12-12 ruling. A run is named
`<session>:<number>`, and the hooks use the session's latest. After `clear`, the agent must record
again. A decision with no linked test is shown as "untested" and, as today, does not hold by itself.

| PR | Adds | Done when |
| --- | --- | --- |
| 11A | `rerun --python PATH`. No pytest there: exit 2, nothing recorded | The false `failed` above is a test that now refuses |
| 11C | `pyproject.toml` with both packages, the `prefrontal` command, `init` (prints the hook settings, edits nothing), the worktree refusal | CI on both systems installs the built package and runs the T2 case with the installed command, outside the checkout |
| 11D | `SessionStart` and the new records | Recorded hook inputs give the expected text. Resume, clear and a repository with no ledger are tested |
| 11E | The push check and its record | Every refusal above and each allowed case is a test, a push with no premises included, with compound commands, `git -c`, dry runs and a broken ledger. One live session is refused, reassesses, and pushes |

They are built in that order. 11A fixes a merged defect and is worth doing even if the rest is
declined.

## Stage 2: not approved; only if the trial shows the hooks help

| PR | Adds |
| --- | --- |
| 11B | One live ledger shared by all worktrees, in the common git directory. It imports a committed ledger on first use, exports the ledger and its `.head` together, refuses histories that diverge, never overwrites a newer one, and recovers from an export cut off between the two files. Reads and writes take a lock that the system releases if the process dies; a re-run lets go of it while pytest runs, then checks again before writing. **Amends the 2026-12-18 ruling on location** |
| 11F | The same hooks for Codex. Starts with a probe: its hook page was read only through a summary, and nothing was run |
| 11G | A warning during the session, not only at push, when a decision it relied on changes |

## Review and merge

11C adds `pyproject.toml`, so it fires rule A3 and is Joshua's to merge. B8 fires on matching added
lines, so each PR is classified on its own diff.

## Limits

- **An agent can name the wrong decisions,** or write an empty reassessment. The hooks stop a
  silent omission and leave a record to audit. They do not show that the work is right.
- **Rule 4 follows the branch name.** Renaming the branch, or moving its commits to another, loses
  the link to the earlier run. Codex asked for commit ancestry instead, but runs that start from
  `main` are ancestors of every branch, so ancestry alone would hold unrelated work.
- **These are accident guards.** The agent runs as the same user and can edit the ledger or type
  `--by operator`. Only a check outside the session, such as required CI, would change that.
- **A push can get past the check:** from inside a script, through a GitHub tool, or if the hook
  is missing, crashes or times out, since Claude Code then lets the call through. Its fail-closed
  setting would need the hook in the user's settings, where a missing install would block pushes
  in every repository.
- **Stage 1 has no lock.** Two sessions writing at once can break the ledger. It then refuses to
  be read, and pushes stop until someone inspects it.

## Not in this plan

The trial's registration, with thresholds fixed first; a required CI check; a one-step command to
replace a decision; publishing, naming and licensing; and what was deferred on 2026-12-12.

## Decisions (Joshua, 2026-12-23: each as recommended)

1. **Build stage 1 (11A, 11C, 11D, 11E) before the trial?** Recommended: yes. The first draft put
   the shared ledger first too. Codex showed that one checkout, used in sequence, is enough to
   test whether this helps. The cost: the trial says nothing about parallel worktrees.
2. **Is a run held only for decisions the agent names?** Recommended: yes, with everything shown
   also recorded. Holding for everything shown cannot under-report, but stops unrelated work. This
   narrows the 2026-11-22 wording, which speaks of the beliefs "each run was shown".
3. **How is work released after a decision it relied on ends?** Recommended: rule 4. This **amends the
   2026-12-18 ruling** that a held run is released only mechanically, by a new setup on the successor
   or a passing re-run. It is stricter, since a new setup alone no longer releases old work. It is
   also looser, since an agent's recorded reason is accepted where no test exists. The alternative,
   requiring a passing test every time, is stronger but blocks work whose decision cannot be tested.
