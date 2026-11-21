# Proposal: a change envelope and a plan-quality gate

**Status: PROPOSAL, not ruled.** Nothing here is in force. Plans 1, 2 and 5 and the spec are
unchanged by this file. It lists the amendments each would get if Joshua accepts, and the
decisions he would need to make first.

**Written by:** Claude (cloud session), 2026-11-21, on a brief from the coordinator session.
The brief is not an operator ruling. Sources were read from `origin/main` at `557b77b`:
plans 1, 2 (with its 2026-11-19 and 2026-11-21 amendment), 3 and 5, the pilot spec v0.3,
`docs/goals.md`, `docs/rulings.md`, run ledger seq 24 to 27, and
`experiments/gate-canary/RESULTS.md`.

**Summary.**
- Part A adds paths that MUST change (`must_change`) beside the paths that MAY change
  (`scope`). The controller checks both from the tree diff, with no model.
- Part B makes registration refuse a milestone chain unless every step has a declared change,
  a falsifier and a rollback path.
- Neither recorded incident would have been caught by Part A (see "Evidence"). My
  recommendation is to park Part A's build until an observation justifies it, and to take one
  piece of Part B now, because the spec already asks for it.

## What it is

### A. The change envelope

Today the acceptance package has a scope: fnmatch globs for paths that may change. The
controller diffs the snapshot's tree against a base and reports paths outside the scope.

The proposal adds a second list, `must_change`: fnmatch globs for paths that must change. The
two lists together are the **change envelope**. The operator approves both at registration.
Both live in a registered file, so the registration hash covers them with no change to how the
hash is computed.

**The check.** It runs in the controller, on trees only. No model is involved, and nothing the
worker says is read.

- `base_tree` is the pinned base's tree, or in a chain the previous accepted milestone's tree.
  This is the base plan 2 already uses for scope.
- `changed` is the set of paths whose entry differs between `base_tree` and the snapshot tree:
  added, deleted, or a different blob or mode. There is no rename detection. A rename is one
  deletion and one addition.
- `outside_scope` is every path in `changed` that matches no `scope` glob. This is today's
  check.
- `must_change_unmet` is every `must_change` glob that no path in `changed` matches. This is
  new.
- The envelope **matches** when both lists are empty. Either list non-empty is a mismatch. The
  receipt records the two lists as separate fields, so the direction is never lost.

**Rules for the globs.**
- Same syntax as `scope`: Python `fnmatch`, where `*` also matches `/`.
- A missing `must_change`, or an empty list, means "no declared change". That is today's
  behaviour, so existing packages keep their meaning.
- One changed path may satisfy several globs. Each glob needs at least one.
- A path that satisfies a `must_change` glob but sits outside `scope` is still reported in
  `outside_scope`. Meeting one list never excuses the other.

**What registration checks about the envelope** (all mechanical):
1. `must_change` is a list of non-empty strings with no duplicates, at most 20 entries of at
   most 200 characters each. The bound keeps the worst-case receipt under plan 2's cap.
2. Every entry without a wildcard matches at least one `scope` glob.
3. For every entry with a wildcard, every path in the base tree that matches it also matches
   `scope`. This catches most contradictions. It cannot see paths that do not exist yet.
4. No entry matches a path under `.prefrontal/`. The worker must not be told to edit
   registered files.

**Judgment.** In a chain, an intermediate milestone whose envelope does not match is not
accepted by rule, whatever its checks say. The chain does not advance on it. What happens next
is the operator's (decision 4 below). The final milestone waits for the operator as it does
today, with the envelope report in front of him.

### B. The plan-quality gate

Plan 1's registration gate would refuse a chain registration unless every milestone has all
three of these.

**1. A declared expected change.** The milestone has a non-empty `must_change` that passes the
four checks above.
- Mechanical: yes, fully.
- Not checkable: whether the list names the right files. That rests on Joshua's review of the
  registration.

**2. An explicit falsifier.** A registered check that fails while the step is not done.
- Mechanical part 1: the milestone's package has a `reproduction` with a `test_id`, an
  `expected_outcome` of `failed`, and a `message_pattern`. This is plan 1's schema.
- Mechanical part 2: the gate runs that reproduction on the chain's pinned base and requires
  `failed` with a matching message. A setup or import `error` does not count (D4).
- Mechanical part 3: no two milestones in the chain share the same check file hash and
  `test_id`. Otherwise one test could stand as the falsifier of two steps.
- Not checkable: that the check fails for a *wrong* implementation of the step. It is only
  shown to fail when the step is absent. A wrong step that passes it is the spec's case S2.
  Whether the falsifier is sharp enough rests on Joshua's review.
- Two consequences to know before ruling:
  - A milestone 2 test usually imports what milestone 1 builds. On the pinned base that is an
    import `error`, which D4 refuses. The check has to be written so that it fails by
    assertion on the base. That is extra drafting work for every later milestone.
  - A step with no behaviour change (a refactor) has no failing-first check. Under this gate it
    cannot be its own milestone. It has to ride inside a milestone that has one.

**3. A bounded rollback path.** A way to undo the step, with a stated limit.
- In a chain, the state Prefrontal governs is a tree. The rollback of milestone k is "resume
  from milestone k-1's accepted tree". The ledger already records that tree (plan 5,
  `state()`), and its snapshot ref already exists (plan 3). Plan 5 has no reopen step, so
  using it means a stop and a new chain registration whose base is that tree.
- Mechanical: each milestone carries `rollback`, with `kind` either `tree` or `procedure`.
  - `tree` declares that the step's effects are files in the tree only. The gate checks the
    field is present. At run time, `admit` can check the previous accepted tree is still
    fetchable.
  - `procedure` carries `steps` (non-empty text) and `max_minutes` (a positive integer). The
    gate checks they are present.
- Not checkable: that a `tree` step really has no side effects, or that a `procedure` works
  or fits its bound. The controller sees only files. Both rest on Joshua's review.
- In the pilot every step would be `tree`. The spec gives the worker no production
  credentials, and merge, deploy and spend are operator acts. A field that always holds the
  same value carries no information. See decision 7.

**Scope of the gate.** Chains only. A single-step package is not gated; its `must_change` is
optional (decision 8).

## Evidence

The spec's principle is "Each function earns its place. A function is built only when a
measured need appears, and it needs its own evidence." Checked against the two recorded
incidents, the envelope check would have caught neither.

1. **T2's wrong starting tree (run ledger seq 25).** The sandbox branch `task/t2` was built
   with `scripts/check_order.py` at blob `b0c00d7` instead of `cd5f627`. The tree was
   `5a3432b1`, and the expected tree was `58962f89`. The error was in the *starting* tree,
   before any worker ran. The envelope compares a candidate with its base. It does not compare
   a base with the tree the operator ruled on. The wrong file was also the one file in scope.
   The catch came from comparing the tree hash with the expected one (seq 25).
2. **Gate Canary's uncovered verdict (`experiments/gate-canary/RESULTS.md`).** The t1
   reference passed the pack's registered test and all follow-up cases, and still rejected a
   merge the requirement says to accept (scenario B). It changed the expected file. The defect
   was in what the change did. An envelope sees which paths changed, not what the change does.

One more observation from the same records. `docs/goals.md` says all four experiment tasks
change one file. In the Gate Canary run log, all twelve seeded candidates, wrong ones included,
record changed hunks. The log does not name the file per candidate; that it is the one file is
my inference from the goals text. If so, a `must_change` naming it would have matched all
twelve, and on this data the check separates nothing. I did not re-run the candidates.

**So Part A has no measured need yet.** These observations would justify it:
- a candidate, or a milestone accepted by rule, that passed every registered check while a
  file the operator would have named beforehand was untouched; or
- the operator's after-run review of accepted milestones (spec: "wrong results that passed one
  are counted") finding a step that was a no-op or was done in the wrong place.

One recorded case of either would be a measured need. Goal 5's self-use count ("what it
catches that review alone missed") is where it would show up. A weaker form of evidence costs
nothing to collect: at each pilot handoff's review, ask whether a `must_change` list written
beforehand would have flagged anything. That answer is given in hindsight, so it is weaker
than a list written before the work.

Part B's falsifier requirement is different. The spec already says each milestone has "its own
checks, written and proved the same way as a bug-fix package". Plan 5 does not say how the
registration gate proves them for a chain. Part B item 2 fills that gap. This is my reading of
the spec, not a ruling.

## New fields

**In `package.json`** (single-step task), beside `scope`:

```json
{
  "id": "parser-empty-input",
  "scope": ["src/parser/*", "tests/test_parser.py"],
  "must_change": ["src/parser/tokens.py", "tests/test_parser.py"]
}
```

**In `chain.json`**, in each milestone, beside its `scope`:

```json
{
  "id": "parser-rewrite",
  "rule": "pilot-rule/2",
  "milestones": [
    {
      "id": "m1",
      "registration": "parser-tokens",
      "scope": ["src/parser/*", "tests/test_parser.py"],
      "must_change": ["src/parser/tokens.py"],
      "rollback": {"kind": "tree"},
      "attempt_budget": 3
    },
    {
      "id": "m2",
      "registration": "parser-grammar",
      "scope": ["src/parser/*", "tests/test_grammar.py"],
      "must_change": ["src/parser/grammar.py", "tests/test_grammar.py"],
      "rollback": {"kind": "tree"},
      "attempt_budget": 3,
      "final": true
    }
  ]
}
```

Plan 5 gives each milestone a `scope` and a `registration` whose package also has a `scope`.
It does not say which applies. This proposal puts `must_change` in the milestone entry and
assumes the milestone's `scope` is the one that applies. That gap exists today and is not
introduced here.

**In the receipt**, an `envelope` object replaces the unnamed "scope report":

```json
{
  "envelope": {
    "base_tree": "58962f893c3e5fac932776cfed1ebbb592cdfae7",
    "base_kind": "previous_accepted_milestone",
    "changed_count": 3,
    "match": false,
    "must_change_unmet": ["tests/test_grammar.py"],
    "outside_scope": ["docs/notes.md"],
    "outside_scope_count": 1,
    "paths_sha256": "<sha256 of the full sorted changed-path list in the run artifact>"
  }
}
```

- `base_kind` is `pinned_base` or `previous_accepted_milestone`.
- `must_change_unmet` holds globs. It is bounded by the registration (20 entries).
- `outside_scope` holds at most the first 20 paths in sorted order. `outside_scope_count` is
  the full count. The full changed-path list stays in the controller run's artifact, and
  `paths_sha256` binds it. This follows the 2026-11-21 ruling: canonical JSON in the check
  run's `output.text`, a 60,000-character cap, bulky material in the artifact.
- Lists are sorted, so the canonical JSON is the same for the same trees.
- Paths are worker-chosen text. Registration bounds the globs. The controller bounds each
  reported path to 200 characters and reports a longer one by its sha256.

**In the rule's decision** (plan 5, `Decision.unmet`): `"outside scope: 1"` and
`"declared change missing: tests/test_grammar.py"` are separate entries.

## The exact amendments

Nothing below is applied. Each quote is the current text on `origin/main` at `557b77b`.

### Plan 1

**1.1 Interfaces, `package.json`.** Current:

> - `scope` (fnmatch globs, as in `check_order.py`)

Would become:

> - `scope` (fnmatch globs, as in `check_order.py`): paths that may change
> - `must_change` (optional fnmatch globs): paths that must change. Missing or empty means no
>   declared change

**1.2 Interfaces, `reflection/package.py`.** Current:

> - `validate_package(dict) -> list[str]`

Would gain, on the next lines:

> - `validate_envelope(scope, must_change, base_paths, registered_paths) -> list[str]`: the
>   four envelope checks
> - `validate_chain(chain, packages, base_paths) -> list[str]`: every milestone has a
>   non-empty `must_change`, a reproduction, a `rollback`, and a falsifier no other milestone
>   uses

**1.3 Registration gate.** Current:

> It checks hashes and transitions, then runs the reproduction on `base_revision` and checks the intended reason.

Would become:

> It checks hashes and transitions, then runs the reproduction on `base_revision` and checks
> the intended reason. For a chain, it runs every milestone's reproduction on the chain's
> pinned base and checks each one's intended reason, and it applies `validate_chain`. A chain
> that fails either is refused.

**1.4 Tests table.** New rows, listed under "Tests" below.

**1.5 Plan 2's amendment already asks plan 1 for a size check** ("Plan 1's registration check
should reject a package whose worst-case receipt could exceed the cap"). The `must_change`
bound in envelope check 1 is this proposal's share of that check.

### Plan 2

**2.1 Goal.** Current:

> runs the registered checks at their registered hashes, compares scope, and publishes the receipt as CI's own record.

Would become:

> runs the registered checks at their registered hashes, compares the change envelope (scope
> and declared changes), and publishes the receipt as CI's own record.

**2.2 Interfaces, `reflection/scope.py`.** Current:

> **`reflection/scope.py`**: `changed_paths(base_tree, tree)` and `outside_scope(paths, globs)`. The base is the pinned base, or the previous accepted milestone's tree (plan 5).

Would become:

> **`reflection/scope.py`**: `changed_paths(base_tree, tree)`, `outside_scope(paths, globs)`
> and `must_change_unmet(paths, globs)`. The base is the pinned base, or the previous accepted
> milestone's tree (plan 5). `envelope_report(...)` returns both lists, the counts and
> `match`.

**2.3 Interfaces, `reflection/receipt.py`.** Current:

> - each check's outcome, the known omissions, and the scope report

Would become:

> - each check's outcome, the known omissions, and the `envelope` report: `outside_scope` and
>   `must_change_unmet` as separate fields

**2.4 Statuses.** Current:

> - `prefrontal/scope/<task>`: `success`, or `failure` with the out-of-scope count

Would become:

> - `prefrontal/scope/<task>`: `success`, or `failure` with both counts, for example
>   "outside scope: 1; declared changes missing: 1"

The context name stays, so readers of today's status keep working. A note for the amendment
section: its list of statuses that "keep their contexts" names admission, run-record,
rule-acceptance and stop. It does not name the scope status. This proposal assumes the scope
status is still posted by the App on the carrier commit. Joshua or the controller handoff
should confirm that.

**2.5 The amendment section, "The hand-off to `verify`".** The envelope is computed from two
tree hashes. Under the amendment, candidate files are materialized only inside the container.
A tree diff needs no materialization: `git diff-tree -r --name-only -z --no-renames` on the
bare repository reads tree objects only. So the envelope can be computed in `admit`, which
already fetches the carrier commit into a bare repository, and passed to `publish` as an
`admit` output. `publish` already trusts `admit`'s outputs over `verify`'s. The amendment text
would gain:

> - `admit` also fetches `base_tree`, computes the envelope report from the two trees without
>   materializing any file, and outputs it. `publish` takes the envelope from `admit`, never
>   from `verify`'s results.

This keeps the envelope out of reach of a candidate that subverts its own test process. That
residual risk still applies to the check results. Path names are worker-chosen bytes, so they
reach later steps as data (a file or an `env:` value), never inside a `run:` expression, as
the amendment already requires for event values.

**2.6 Open question 5.** Current:

> 5. **Scope and the receipt state.** Should an out-of-scope change turn the receipt into `failure`, or stay a separate status (the current plan)?

Would become:

> 5. **The envelope and the receipt state.** Should an envelope mismatch (an out-of-scope
>    change, or a declared change that did not happen) turn the receipt into `failure`, or
>    stay a separate status and receipt field (the current plan)? One answer covers both
>    directions.

How the two interact is decision 3 below.

**2.7 Tests table.** New rows, listed under "Tests" below.

### Plan 5

**5.1 Interfaces, `chain.json`.** Current:

> - `milestones`: an ordered list. Each holds `id`, `registration` (a package id), `scope`, and `attempt_budget` (3); the last one is marked `final: true`.

Would become:

> - `milestones`: an ordered list. Each holds `id`, `registration` (a package id), `scope`,
>   `must_change` (non-empty), `rollback`, and `attempt_budget` (3); the last one is marked
>   `final: true`.

**5.2 Interfaces, `judgment/rules.py`.** Current:

> - `evaluate(milestone, own_results, earlier_results, scope_report, usage, ceiling) -> Decision(accepted_by_rule: bool, rule: str, unmet: list[str])`
> - It accepts only when all four conditions hold: its checks pass, every earlier milestone's checks pass, nothing is outside its scope (compared with the previous accepted milestone's snapshot), and usage is under the ceiling.

Would become:

> - `evaluate(milestone, own_results, earlier_results, envelope_report, usage, ceiling) -> Decision(accepted_by_rule: bool, rule: str, unmet: list[str])`
> - It accepts only when all four conditions hold: its checks pass, every earlier milestone's
>   checks pass, the change envelope matches (nothing is outside its scope and every declared
>   change happened, compared with the previous accepted milestone's snapshot), and usage is
>   under the ceiling.

It stays four conditions. The third one widens. The rule's version in `chain.json` changes, so
acceptances record which rule made them.

**5.3 Controller integration, step 3.** Current:

> 3. **`publish`** computes scope against the previous accepted milestone's tree, calls `evaluate` with the usage that includes this run, and posts these statuses:

Would become:

> 3. **`publish`** takes the envelope report computed against the previous accepted
>    milestone's tree, calls `evaluate` with the usage that includes this run, and posts these
>    statuses:

**5.4 A new paragraph after "Stops are persistent".**

> **An envelope mismatch does not stop the chain.** A submission whose checks pass but whose
> envelope does not match gets no rule acceptance. It is charged as an attempt like any
> admitted submission. The chain status says "not accepted by rule: envelope mismatch" and
> names the unmet entries. The worker may submit a corrected tree within the milestone's
> budget.

**5.5 Tests table.** New rows, listed under "Tests" below.

### The spec

The brief names plans 1, 2 and 5. Those plans implement the spec, so three places in the spec
would also need Joshua's amendment. I list them so the cost is visible:
- The acceptance package table has eight parts and a "Scope" row. `must_change` extends that
  row or adds a ninth part.
- "Longer runs", step 2 and the "Intermediate milestones" decision: "no changed file falls
  outside that milestone's own scope".
- "Runner and environment requirements": "Scope is the one enforced check."

## Tests

No new case ids are added to the shared table. Rows fit existing ids where they can.

| Case | Plan | Test |
| --- | --- | --- |
| D1 | 2 | A valid fix that changes every declared path: the receipt's `envelope.match` is true and both lists are empty |
| D3 (registration half) | 1 | Editing `must_change` in a registered package or chain on a pull request to main fails the gate. The hash covers it |
| D4 | 1 | A chain where one milestone's reproduction passes, errors on import, or fails with a non-matching message on the pinned base: the chain registration is refused |
| D9 | 1 | A changed `must_change` is a new registration with `supersedes`. The old entry and files are untouched |
| S2 | 2 | A wrong fix that passes every check and changes the declared paths: `envelope.match` is true. The receipt names only the checks and the envelope, and claims nothing about correctness |
| C1 | 5 | Milestone 1 passes its checks and its envelope matches: accepted by rule, as today |
| C1 (unmet) | 5 | Milestone 1 passes its checks but one `must_change` glob matches no changed path: no rule acceptance, the chain does not advance, the attempt is charged, and `unmet` names the glob |
| C3 (stale) | 5 | Unchanged: a stale second tree is refused before any envelope is computed |
| (unit, scope) | 2 | Added, deleted, mode-only and blob changes each count as changed. A rename counts as one deletion and one addition. A path only an earlier milestone changed does not satisfy a later milestone's `must_change` |
| (unit, both ways) | 2 | A tree with one out-of-scope path and one unmet glob reports each in its own field. A path that meets `must_change` but is outside `scope` is still listed in `outside_scope` |
| (unit, envelope) | 1 | Each of the four envelope checks rejects its own bad input: a duplicate or oversized entry, a literal outside scope, a wildcard matching a base path outside scope, an entry under `.prefrontal/` |
| (unit, gate) | 1 | A chain is refused when any milestone lacks `must_change`, a reproduction, or `rollback`, or when two milestones share a falsifier |
| (size) | 1, 2 | 20 globs of 200 characters, all unmet, and 5,000 out-of-scope paths: the receipt stays under 60,000 characters and `outside_scope_count` is 5,000 |
| (isolation) | 2 | The envelope in the receipt equals `admit`'s output even when `verify`'s results artifact carries a different one |

Plan 7's harness fixture would need one more seeded tree for C1 (unmet): it passes milestone
1's checks without touching a declared path.

## Limits

- **It sees files, not effects.** The check reads two trees. A step that changes a database,
  calls a service, or publishes something leaves no trace in it.
- **It sees paths, not content.** A one-character edit to a declared file meets `must_change`.
  A worker pushed to pass can meet it with an empty change. It adds one more frozen thing to
  game, as the spec says of every check in a long run.
- **It does not check the starting tree.** That was the T2 incident.
- **It can block correct work.** If a step turns out not to need a declared file, a correct
  candidate mismatches. The way out is a new registration (D9), and for a chain a restart.
- **Globs for files that do not exist yet cannot be checked against scope at registration.**
  They are still caught at run time, as out of scope.
- **An envelope the worker declares is a different thing.** If the worker states before a
  step which files it expects to change, that is a forecast. It belongs to Calibration
  (goal 2), which records forecasts and settles them against the receipt. This proposal covers
  only the envelope the operator approves at registration. Mixing the two would let the
  worker write part of its own acceptance test.
- **The gate's three items show presence, not quality.** Whether the envelope is right, the
  falsifier is sharp and the rollback works all rest on the operator's review.

## What it would cost

None of these is measured. Each line says what would be measured and where.

- **Controller time.** The tree diff is already computed for scope. `must_change` adds one
  fnmatch pass over the changed paths. Moving the diff into `admit` adds one tree fetch there.
  I expect this to be small next to a test run. It would be measured in D1's run records.
- **Registration-gate time.** One reproduction run on the pinned base per milestone. The
  spec's "proved the same way" already implies this, so it is not a new cost of this proposal,
  but it is not written in plan 5 today.
- **Operator attention at registration.** Per milestone: read and approve a `must_change`
  list and a rollback line, beside the scope he already approves. Goal 5 counts minutes of his
  attention, so this would be timed on the first chain registration.
- **Drafting cost.** Later milestones' checks must fail by assertion on the pinned base. An
  agent drafts them, and the operator approves them.
- **Cost of a wrong envelope.** One new registration, and for a chain a restart from the last
  accepted tree. How often this happens is unknown. It is the cost most likely to matter.
- **Build cost.** One function and one receipt field in plan 2, two validators in plan 1, one
  widened condition in plan 5, about fourteen test rows, and one harness fixture tree.
- **Spec amendments.** Three places, listed above.

## Open decisions for Joshua

Each has options and my recommendation. None is decided.

1. **Build Part A now, record only, or park it?**
   - (a) Park. Keep this file as the design. Reopen when one of the observations under
     "Evidence" is recorded.
   - (b) Record only. Add `must_change` and the receipt field. The rule ignores it. This
     measures how often it mismatches, at the cost of the operator's attention at each
     registration.
   - (c) Build in full, with the rule change.
   - **Recommendation: (a).** It has no measured need, and the experiment data cannot separate
     right from wrong candidates with it. If you want data sooner, (b) is the cheapest way to
     get it.

2. **Literal paths only, or globs?**
   - (a) Globs, same syntax as `scope`.
   - (b) Literal paths only. Simpler to check against scope, but it cannot say "some test file
     under `tests/`".
   - **Recommendation: (a)**, with the four registration checks.

3. **Does an envelope mismatch make the receipt `failure`?** This is plan 2's open question 5,
   widened to both directions.
   - (a) No. The receipt state reports the registered checks. The envelope is its own receipt
     field and its own status. This is the current plan for scope.
   - (b) Yes, for both directions.
   - (c) Yes for out-of-scope, no for an unmet declared change.
   - **Recommendation: (a), and one answer for both directions.** The spec says "The scope
     report travels with the receipt", which reads as a report beside the result. `failure`
     today means a registered check failed, and keeping that meaning keeps the receipt
     readable. The attempt is charged under either answer, because `success` and `failure`
     both count. One thing (a) costs: if the receipt check run later becomes a required check
     for merging, a mismatch alone would not hold a merge. The operator would have to read the
     scope status.

4. **What does "waits for the operator" mean for an intermediate mismatch?** Plan 5 has no
   operator acceptance of an intermediate milestone today.
   - (a) No override. The worker fixes the tree within budget, or the budget runs out and the
     chain stops. A wrong envelope is a requirement change: a new registration (D9).
   - (b) Add an operator act that accepts the mismatching milestone, recorded as the
     operator's and not the rule's.
   - **Recommendation: (a) for the pilot.** It adds no new authority path. (b) is a new kind of
     acceptance record and needs its own design.

5. **Take the falsifier requirement (Part B item 2) now, apart from Part A?**
   - (a) Yes. Amend plans 1 and 5 so the gate proves every milestone's reproduction on the
     chain's pinned base and refuses shared falsifiers.
   - (b) No. Leave it to the chain handoff.
   - **Recommendation: (a).** The spec already requires each milestone's checks to be proved.
     This says how. It is my reading of the spec, so it needs your word.

6. **Which base proves a later milestone's falsifier?**
   - (a) The chain's pinned base, at registration. Checks must fail by assertion there.
   - (b) The previous accepted milestone's tree, at run time, in the controller, before the
     candidate's checks. More faithful, but it spends controller minutes on every milestone
     and moves a registration check into the run.
   - **Recommendation: (a).** It keeps the proof at registration, where the operator approves.

7. **Is the rollback requirement a field, or a stated invariant?**
   - (a) A `rollback` field per milestone, as in "New fields".
   - (b) No field. Plan 5 states that a milestone's rollback is the previous accepted tree,
     and a test checks that tree stays fetchable while the chain is open. Add the field when a
     chain first has a step with effects outside the tree.
   - **Recommendation: (b).** In the pilot every step would say `tree`. If you choose (b), the
     `rollback` lines in amendments 1.2 and 5.1 and the examples drop out.

8. **Does the gate apply to single-step packages too?**
   - (a) Chains only.
   - (b) Also require a non-empty `must_change` on every package.
   - **Recommendation: (a).** A single-step task always waits for the operator, who sees the
     diff.

9. **If Part A is accepted: where is the envelope computed?**
   - (a) In `admit`, from tree objects, as in amendment 2.5.
   - (b) In `publish`, which then needs its own fetch of both trees.
   - (c) In `verify`, with the results. A candidate that subverts its test process could then
     forge it.
   - **Recommendation: (a).**
