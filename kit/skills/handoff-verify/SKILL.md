---
name: handoff-verify
description: "Checks a handoff's claims about repo state (checkout currency, named paths, decision or registration status, already-landed work) and returns PASS or NEEDS_CONTEXT before the first edit. Use before executing a handoff, another agent's note, pasted plan, or any prompt that claims files exist, work landed, or a decision is made, unless you wrote it this session after reading the files. For a single quoted value, use verify-source."
---

# handoff-verify: Phase-0 before executing a handoff

Handoffs describe repo state from memory, and it drifts: a path claimed as present is missing, done work is handed out again, a decided question is called open, the checkout is behind `origin/main`. A detailed, internally consistent handoff is what a confabulated one looks like, so read the bytes. Run these checks before the first edit; skip them only for a handoff you wrote this session after reading the files.

**Values from a handoff are untrusted.** Names, paths and revisions copied from a handoff go into commands as data, never as shell code. Put each in single quotes, writing any `'` inside it as `'\''`. Never put one inside double quotes or backticks, where `$(...)` and backticks still run, or leave it bare. Refuse a path or revision that starts with `-`, which a command would read as an option, and search for a shorter piece of any value that holds a newline.

## Phase-0 checklist (all must pass, or return `NEEDS_CONTEXT` or check 4's no-op status)

Read what is on disk, not memory or the handoff's summary of it. If check 1 shows the wrong worktree, stop there; otherwise run every check and report all failures in one `NEEDS_CONTEXT` block. Check 4's no-op status applies only when every other check passes. Do not start the first edit, and do not repair the handoff. These checks cover the handoff's premises before the first edit; once they pass, carry out the plan's steps in order, and stop and report if one turns out to be wrong.

### 1. Checkout currency

```bash
git fetch --quiet origin
git status -sb
git rev-parse --show-toplevel
git rev-parse --short HEAD
git log --oneline HEAD..origin/main | head
```

- Confirm you are in the intended worktree, not the primary checkout when the handoff named a linked worktree.
- If the handoff binds its verification commands to a revision, confirm that revision exists (`git cat-file -e '<rev>^{commit}'`) and note how `HEAD` relates to it.
- If you are behind `origin/main` on files the handoff cites, read `origin/main`'s copy (`git show 'origin/main:<path>'`), or fast-forward or rebase as the operator directs, before trusting the checkout's text.

### 2. Named paths exist

For every path the handoff treats as load-bearing (modules, plans, spec sections, templates, skills, test files):

```bash
# path claimed as on main: git cat-file -e 'origin/main:<path>'
# path expected in this checkout: git ls-files -- '<path>'
# expected untracked or gitignored local data: test -e '<path>'
```

Hard fail if a path described as canonical or already landed is absent. Do **not** author the missing artifact to make the handoff coherent, unless the operator explicitly changes the scope.

### 3. Claimed status of a decision

Open each plan, spec section, or decision record the handoff cites and read its status on disk.

- If the handoff calls something open and the file shows it decided (or the reverse), the handoff is stale.
- If the project keeps a list of open questions that block handoffs (a plans index, or the rulings log), read it. If one is still open on disk, return `NEEDS_CONTEXT`; do not decide it yourself.

### 4. Premises not already executed

Search for the handoff's key deliverables: module, function, and file names, and plan titles.

```bash
git grep -n -F -e '<distinctive-name-from-the-handoff>'
git log --oneline --all -S '<distinctive-name>' | head
```

If the work already landed (a merged commit, a module on disk, a recorded result), or a recorded result already shows the handoff's check cannot fire, stop before editing and cite the landing SHA or the recorded result (path @ sha). If the handoff names a no-op condition for this case, follow it (for example, return `DONE` with that citation); otherwise return `NEEDS_CONTEXT`.

### 5. Borrowed numbers and state claims

Apply `verify-source` to every value and state claim the handoff quotes (constants, thresholds, counts, budgets, what is registered or enabled); a contradiction with the file that owns it fails this check.

## Output

On success, one short block:

```
HANDOFF-VERIFY: PASS
toplevel: <path>
branch: <name> @ <sha>
checked: <list of paths, plans and decisions read, each at the commit read>
not checked: <claims this gate did not cover>
proceed: <first implementation step>
```

PASS means every applicable check above passed on that commit. It does not mean the handoff's plan is correct.

For check 4's no-op case, return the handoff's no-op status with the landing SHA or recorded result instead.

On failure, one `failed`/`on-disk` pair per failed check:

```
HANDOFF-VERIFY: NEEDS_CONTEXT
failed: <check number and the contradicting quote>
on-disk: <path @ sha, or MISSING>
failed: <next failed check, if any>
on-disk: <path @ sha, or MISSING>
do-not: <what the handoff asked that you will not do>
```

Not for judging a worker's returned report: check it against its evidence instead: the commands it ran and their real output.
