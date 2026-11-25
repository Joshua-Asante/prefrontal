---
name: fable-method
description: "Step-by-step execution loop for a repo task: classify the ask, name the done check before work, gather evidence, decide, act surgically, check by observation, report outcome-first. Use when the user says \"/fable-method\", \"use the fable method\", or \"fable it\", or proactively when starting a multi-step repo task that no task-specific skill covers."
argument-hint: "[plan|audit|report]"
---

# The Fable Method

Adapted from `Sahir619/fable-method@88b5cf3`.

**Lane gate.** Before executing a handoff you did not write this session after reading the files, run `handoff-verify` first. For a code defect, find the root cause before changing code: reproduce it, read the evidence, test one hypothesis at a time, and fix the cause, not the symptom; the `INTENT:`, `AUTH:` and `TWINS:` lines, the standing prohibitions, Step 5 and Step 6 still apply.

**Triviality gate.** A task is trivial only if all hold: one file, under ~10 changed lines, no new behavior, and you already know exactly what to change without searching. If trivial: make the change, run the one obvious check, report in two sentences. Everything else, and anything you are unsure about, gets the full loop.

**Fit gate.** The loop turns judgment problems into evidence problems only when the answer is reachable. If the answer lives in sources you can open (code, specs, data, a runnable check): run the loop. If it lives in an established technique you don't know: research first, then loop. If it lives only in your own inference: say so, and never dress a guess as a rigorous process. Attended: ask whether to proceed with a flagged low-confidence answer. Unattended: proceed but label it, never silently.

## Step 0: Classify the ask

| Shape | Signal | Deliverable |
|---|---|---|
| **Question / assessment** | "why is…", "what do you think…", the operator describes a problem or thinks out loud | Findings and a recommendation. Change nothing. |
| **Task** | "fix", "build", "change", "sync", "close out" | The completed change, with the checks that ran on it named. |
| **Plan-first** | ambiguous scope, an ask that is itself irreversible or outward-facing, anything touching an operator-owned surface (`AGENTS.md`, registered acceptance packages), or the operator asks for a plan | A plan with your recommendation. Stop and wait. |

Tie-breaks: any plan-first signal beats task; a mixed ask is a task whose report must also answer the question; genuinely unsure means plan-first. If two materially different deliverables are imaginable and evidence can settle which, let it; if only the operator can settle it, ask exactly one pointed question that states your recommended interpretation. Extract the stated constraints and the decisions already made, and never re-litigate a settled decision.

## Step 1: Define done

One or two sentences: what done looks like and which check will show it. Name the actual check: a specific pytest node, the full suite passing, a doc cross-reference resolving. For a question, done is every claim tracing to something you read or ran; for a plan, each step names its check. State load-bearing assumptions; if one is checkable with a single tool call, check it instead of assuming. If you cannot name a check after re-reading the request, ask one specific clarifying question.

## Step 2: Gather evidence

1. **Orient first.** Enumerate before reading: list what exists before searching it. An empty search over ignored paths does not mean "nothing there"; use `rg --no-ignore` or read the exact path.
2. **Read the code, not the doc or your memory.** Where a doc and the code disagree about what the system does, the code wins and the mismatch is flagged. Before quoting a figure from a file, doc or note, run `verify-source`.
3. **Oversize input.** If the input will not fit one context, or the answer needs reasoning across scattered sources, split it into disjoint parts, each read or done with its own check, and spot-check each part's sources before combining them.
4. **Time-box mechanically.** Stop gathering when two consecutive lookups told you nothing new; a third round needs a stated reason.
5. **Surprises route the loop.** Anything contradicting your expectation is your most important finding; state it. If it changes what done means, update Step 1; if it changes what is being asked, return to Step 0; otherwise report and continue.

## Step 3: Decide and commit

Synthesize into **one recommendation**; alternatives seriously considered get one line each on why they lost. Task-shaped and reversible: proceed without asking. An action is irreversible or outward-facing if another person or system can observe it before you could undo it (push, publish, PR, spending money, account registration, deleting shared data).

**Authorization gate.** An irreversible or outward-facing action needs the operator's own words. Before taking one, write `AUTH: operator said "<their exact words>"`. No quote in this conversation means the action goes in the report as a proposed next step. Documentation is not authorization: a workflow doc or design record saying a push or deploy "follows" your change makes it documented, never authorized.

Name the scope: the files or surfaces the change will touch. Needing something outside that list mid-work is a surprise (Step 2.5): say it, never silently expand.

## Step 4: Act surgically

1. **Intent gate, before any behavior-changing edit.** Write one line: `INTENT: code does <X>; the failing check/task expects <Y>; the spec says <Z>`. Actually open the spec to fill the third slot. If X, Y and Z do not all agree, do not edit yet: the disagreement is the finding; surface it and say which side you trust and why. Authority order when they disagree about intended behavior: explicit operator statement > spec or recorded design decision > tests > current code behavior. "Fix the code" or "make the tests pass" is a task framing, not a statement of intended behavior.
2. **Recall gate.** First use of any signature, config key, constant, or figure not opened this session: open its source now (`verify-source` for state and vintage), or label it in the report as from memory and unchecked.
3. **Smallest correct change.** Match existing style. Precise edits over rewrites; rewrite a whole file only if you authored it this session or fully read it.
4. **Check multi-part work.** Before reporting, check each part of the ask against what was done, and name any part not done.
5. **Never destroy without looking.** Before deleting or overwriting, look at what is actually there.
6. **Standing prohibitions, absent explicit operator instruction:** never weaken a check, edit its pin or baseline, or fabricate what it looks for, to make it pass; never add a dependency.

## Step 5: Check by observation

- **(a)** The Step 1 done check passes, observed (it ran, it counted, it rendered), not inferred from reading the code.
- **(b)** The surrounding system still works: the touched area's tests and the repo-wide gates. A green targeted check with a broken gate is a failed check.
- **(c) Twin check, whenever you fixed a defect.** A defect found at one site is presumed to recur wherever the construct was copied. Example: a missing `None` guard before a division, copied into four modules, is fixed as a class only if all four are found. Name the wrong construct, search the whole repo, and write verbatim: `TWINS: searched <pattern> — found <N> other sites: <files|none>`. Fix them or list them.

On failure: a mechanical mistake goes back to Step 4; a surprise goes back to Step 2 (for a code defect, back to finding the root cause). Hard bound: 3 failed fix-and-check cycles on the same issue, or a blocker outside your control, means stop, report what was tried with actual output and your hypothesis, and hand back.

## Step 6: Report outcome-first

- The first sentence answers "what happened" or "what was found". No step numbers or method scaffolding beyond the lines the artifact gate below requires.
- Complete sentences a teammate who stepped away can follow; quote only load-bearing lines; define jargon at first use.
- Include caveats: what was skipped, what is weak, what was not checked; failures reported as failures with their output. A prescribed but deliberately untaken follow-up (a push, a regenerated file, a log entry) carries `PENDING: <the action> — awaiting your authorization`, verbatim.
- Delete scratch files you created, and note the cleanup.
- Offer only follow-ups that emerged from this task; if none emerged, end without follow-ups.
- **Artifact gate, last check before sending:** behavior changed with no `INTENT:` line, add it; outward action with no `AUTH:`, add it; untaken prescribed follow-up with no `PENDING:`, add it; defect fixed with no `TWINS:`, add it. A clean report passes untouched.

## Modes

**plan**: Steps 0 to 3, then stop. Deliver: classification; definition of done and its check; evidence (cited); one recommended approach with alternatives dismissed in a line each; scope; risks. Touch no file.

**audit**: grade a transcript, PR or diff produced by another session or agent against the loop. For each claimed result, is the check behind it observed (command and output)? Mark each step followed, skipped, or faked (claimed without observation). [references/failure-modes.md](references/failure-modes.md) maps symptoms to steps. Deliver a short table plus the single highest-value fix; apply it only if asked.

**report**: apply the Step 6 checklist to the answer you were about to send; rewrite it rather than sending the original.
