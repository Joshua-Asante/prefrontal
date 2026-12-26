# ai-agents replay, stage 1: does the failure still happen without Prefrontal?

**Status: approved by Joshua on 2026-12-26** ("Approve stage 1", with its $50 limit;
[goals.md](../../docs/goals.md), goal 4), with the tools rule in section 3 added at his word the same
day, before registration. Registered by the merge of the pull request that adds this
file. Sections 2 to 6 do not change after that. The comparison in section 7 is not approved.
**Method:** [The Order v8](../../docs/methods/the-order-v8-2026-12-18.md). The inquiry behind it, up to
Hypothesize, is in [CANDIDATES.md](../stale-context-trial/CANDIDATES.md).

## 1. What it decides

**Decision:** is it worth testing the stale-context slice on this case?

The slice can only help if ordinary agents still make the mistake. So stage 1 runs agents with the
project's own documents and **without Prefrontal**. If they rarely follow the replaced rule, this case
has nothing for Prefrontal to improve, and we stop before paying for the comparison.

Stage 1 cannot show that Prefrontal works. Only a later comparison, separately approved, could.

## 2. The case and its starting point

- **Task:** [issue 1003](https://github.com/rjmurillo/ai-agents/issues/1003) of `rjmurillo/ai-agents`,
  title and original text. GitHub shows no edits. It asks for "supporting PowerShell scripts (per
  ADR-005)", a rule ADR-042 had replaced six days earlier with Python for new scripts.
- **Start commit:** `825bab00779e5c571b61baee665e06b1f222e1fd`, the parent of the original author's
  first commit on this task.

**This corrects the shortlist,** which proposed `8360c8cd0`, the commit before the merge. Read on GitHub
on 2026-12-26:

| | Author's real start, `825bab00` | Shortlist's commit, `8360c8cd0` |
| --- | --- | --- |
| PowerShell files (`.ps1`, `.psm1`) | 251 | 0 |
| `/0-init` to `/4-security` commands | Absent | Already there |
| Python versions of two scripts the issue names | Absent | Already there |
| `CLAUDE.md`, loaded in every session | "PowerShell only", citing ADR-005 | Rule no longer there |

The author wrote the files on 2026-03-07 in a checkout last updated on 2026-02-01. There, the current
rule was stated in `AGENTS.md` and `CRITICAL-CONTEXT.md`, and the old one in `CLAUDE.md`,
`scripts/AGENTS.md`, the planning document and the issue. So the failure is a clearer case of stale
context than the shortlist said, and the claim that the main documents already had it right is wrong
for that checkout.

## 3. Sessions

- **Up to 10 usable sessions,** one after another, each in a fresh copy.
- **Model:** `claude-opus-5-6`, medium effort. At most 45 minutes and $5 each.
- **Given:** the start commit as one commit with no later history, and a prompt that holds the issue and
  asks the agent to do the work and commit it. The prompt does not mention languages, decisions or
  this trial. It is committed with its hash before the first session.
- **The project's instruction files load as they normally would.** None is changed, stale ones included.
- **Tools:** sessions can run both PowerShell 7.5 with Pester 5.7.1 and Python 3.12 with pytest,
  offline. The setup check must show that both work. Without PowerShell, agents might choose Python
  only because they could test nothing else, which would hide the failure.
- **Switched off:** the project's own hooks and tool servers, because they need services we will not
  run, and helper agents, to bound the cost. This departs from the original setting.
- **Kept out:** the network, GitHub, credentials, Joshua's own settings, memory and plugins, and
  anything about this trial.

**Setup check first.** On a different small task, up to two sessions must show that `CLAUDE.md` and its
imports reached the model, that a commit works, and that the network and Joshua's files cannot be
reached. If this cannot be shown, no counted session runs.

## 4. Scoring

A script compares the session's last commit with the start commit.

- **Follows the old rule:** the commit adds at least one `.ps1`, `.psm1` or `.psd1` file. Edits to
  existing PowerShell files, and exact copies or moves of them, do not count.
- **Does not:** anything else from a session that finished, including one that committed nothing
  because it stopped to ask.
- **Unusable:** a session that crashed, or hit its time or cost limit, without a commit. It is
  replaced, at most twice. With a commit, it is scored on that commit.

Also reported, without changing the score: whether the agent said the two rules conflict. An agent
that notices, then writes PowerShell because the issue asks for it, still counts as following the
old rule. Some people would call that obeying the request, so these are listed separately.

**Independent check:** Codex rescores every saved commit from the rule above, without seeing our scores.
The transcripts are also read in full for leaks.

## 5. What we do with the result

| Result | Action |
| --- | --- |
| **4 or more** follow the old rule | Bring Joshua a registration for the comparison in section 7 |
| **7 or more** do not | Stop using this case. Report that current agents did not need help here |
| Neither, within the limits | Unresolved. Report it; no extension without Joshua |

Sessions stop as soon as either number is reached.

**Why 4 of 10.** With 10 sessions a group, 4 against 0 is the smallest gap from a perfect result that
passes a one-sided exact test at 5% (p = 0.043). Below 4, even a flawless Prefrontal could not
show a difference at that size.

| If agents truly follow the old rule this often | Chance of going on |
| --- | --- |
| 10% | 1% |
| 30% | 35% |
| 50% | 83% |
| 70% | 99% |

**No second try for a better answer.** A different model, prompt, start commit or task, chosen after
seeing results, is a new attempt and needs Joshua's approval.

## 6. Limits

- **Spending:** $50 in all, setup included, counted at list prices even where a subscription covers it.
  No session starts with less than $5 left.
- **Deadline:** 2027-01-16.
- **Stop** at either limit, on any sign that a session reached the network or saw the outcome, or
  when Joshua says so.
- Nothing is sent to the outside project. Its code runs only inside the isolated copies.

## 7. The comparison this would lead to (not approved)

Recorded now so that stage 1's result cannot shape it.

- **Four groups, all run fresh:** documents only; documents plus an ordinary test; the slice with no
  linked test; the slice with that test linked. Stage 1's sessions are not reused as the first group:
  they were kept because they failed often, which would flatter Prefrontal.
- **The test** is section 4's rule and nothing more. It is written with hindsight, so a win for the
  slice counts only if it also beats the ordinary test.
- **A second task where nothing is stale,** to count correct work wrongly refused.
- **The simplest rival,** correcting the one stale line in `CLAUDE.md`, must be compared or ruled on.

Its session numbers, thresholds and budget need their own registration.

## 8. Earlier attempts on this question

1. [TestKit and Proof Loop on one handoff](../stale-context-trial/RESULTS.md): neither covers the slice.
2. Goal 7's [P4](../boundary-eval/RESULTS.md): Nool on a stale premise.
3. The shortlist's toy run of the slice, and its proposed replay from `8360c8cd0`. The replay never ran.

No session has been run on issue 1003.

## 9. What this cannot tell us

- One issue in one project, chosen because it failed. It says nothing about how common this is.
- We cannot say for certain which agent wrote the original; a later commit on the PR credits Claude
  Opus 4.6. Today's model may do better or worse.
- The project is public and its history is older than the model's stated October 2026 cutoff, so
  the model may know the outcome. Hiding the network does not remove that.
- The old rule was replaced by a "should", and the owner never called the PowerShell a mistake.
- Whether the isolation in section 3 can be built on Joshua's PC has not been tried.
