# Proposal: a change envelope and a plan-quality gate

**Status: RULED 2026-11-21.** Joshua accepted every proposed position at head `ae1193f`, as
written below. His words are in "The ruling" just after this paragraph, and the row in
[rulings.md](../rulings.md) cites them. Part A (the change envelope), with decisions 1, 2 and
9, is parked; the rest is applied to plans 1, 2 and 5 and to the spec, each amendment marked with
the ruling date. The body below is the proposal as it was ruled on, with Gemini's four
corrections, which the ruling asked for. Where it says "would become" or "not applied", read
it as the design record; the plans and the spec hold the text in force.

## The ruling

Joshua's words, given in the cloud Claude session that wrote this file (session 1), on
2026-11-21, exactly as he sent them:

```text
Ruling on PR #25 (change envelope and plan-quality gate), at head ae1193f8a728e1b788a937cd9930c8812574b5f5.

Claude, Codex (PR comment 7058921063) and Gemini all agree with every proposed position at this head, and I accept them as written in the proposal at ae1193f:

1. Part A (must_change): (a) park. Keep the proposal as the design. Reopen when a handoff passes despite omitting a file I had identified before the work.
2. Literal paths or globs: (c) defer with Part A.
3. Envelope or scope mismatch and the receipt: (a) the receipt state reports the registered checks only. Scope is its own field and status. Automatic advancement needs both to pass. This also answers plan 2's open question 5 for today's scope check.
4. Intermediate mismatch: (a) no operator override in the pilot. The worker fixes the tree within budget, or the chain stops, and a wrong scope is a new registration.
5. Falsifier requirement: (a) take it now. A per-milestone behavioural falsifier, frozen at registration, must fail by assertion: the JUnit message starts with "AssertionError: " and its first line after that starts with the registered literal reason_prefix. Include the test that pins pytest's message format.
6. Proving a later milestone's falsifier: (b) on the preceding accepted tree, as its own controller run, bound to registration hash, milestone, check file hash, test_id and predecessor tree, never repeated while in flight or once conclusive. Outcomes:
   - refuted (already passes): hard stop;
   - unresolved: hard stop;
   - in both stops, no worker attempt is charged, the predecessor's acceptance stands, and a new registration is needed;
   - unavailable: admission stays closed, and the identical proof may be retried within budget.
7. Rollback: (b) no field. Plan 5 states the tree-only invariant, and a test checks it.
8. Scope of the gate: (a) chains only, and amendment 1.3a applies the same assertion-and-reason_prefix bar to single-step reproductions.
9. Where the envelope is computed: (d) defer with Part A.

Keep the plan 2 line fix (prefrontal/scope/<task> in the statuses the App posts).

Apply Gemini's four notes when the amendments are made:
- list only 1, 2 and 9 as parked;
- say four outcomes, not three;
- add "or unresolved" to the C1 duplicate-proof test row;
- validate_package rejects \n and \r in reason_prefix.

Next steps:
- Don't push to #25. I will merge it at ae1193f as the proposal.
- Then open a new PR that:
  - adds this ruling to docs/rulings.md with these words;
  - applies the amendments to plans 1, 2 and 5 and the spec;
  - makes Gemini's four fixes.
- That PR goes through review and CI like any other.
```

Codex's comment 7058921063, which the ruling cites, is on PR #25. This session has not read
it; Joshua's statement of its position is the record here.

The original status line, kept for the record: "PROPOSAL, not ruled."

**Written by:** Claude (cloud session), 2026-11-21, on a brief from the coordinator session.
The brief is not an operator ruling. Sources were read from `origin/main` at `557b77b`:
plans 1, 2 (with its 2026-11-19 and 2026-11-21 amendment), 3 and 5, the pilot spec v0.3,
`docs/goals.md`, `docs/rulings.md`, run ledger seq 24 to 27, and
`experiments/gate-canary/RESULTS.md`.

**Revised 2026-11-21 after Codex's review of head `f1d31b2`.** Joshua pasted the review into
the coordinator session, which relayed it. It is a review, not a ruling: none of the nine
decisions is decided. Where Codex and I differ, both positions are shown. The changes: the
falsifier is now proved on the preceding accepted tree (Part B item 2, decision 6), four test
rows are added, every decision carries Codex's position, and this pull request fixes
one line of plan 2's amendment (amendment 2.4).

**Revised again 2026-11-21, on a second relay.** The coordinator reports that Joshua pasted a
six-point list and said of it: "That's Gemini's read, which I largely agree with". The
coordinator was explicit that this is not a ruling. I have only its report of his words. So
the positions under "Open decisions" are now the proposed positions of this file: Codex's
review, with two tightenings from Gemini's read. Every one is still open for Joshua to rule
on. The two tightenings are in Part B item 2: the falsifier must fail by assertion for the
stated reason, checked mechanically, and an additive milestone has a stated way to write
one. Both were tried with pytest first; see "What pytest records".

**Third revision, 2026-11-21.** The coordinator relayed advisory input from Gemini, which it
says Joshua pasted and has not adopted. It is shown as Gemini's position beside mine and
Codex's. It changed my recommendation on one sub-question of decision 6: the later proof is
now its own controller run, not part of the predecessor's verification. The spec passages the
falsifier rule touches are now written as an exact proposed diff, still not applied. This
head also merges `main` (Joshua merged it once at `136bd4e`; I merged it again because the
branch was behind).

**Fourth revision, 2026-11-21, after Codex's written answer on the pull request.** At
Joshua's instruction the coordinator asked Codex five questions about head `8c8feaa`. The
answer is PR comment 7058155721, signed "— Codex" and posted from Joshua's GitHub account,
which the agents share. It agrees on the single-step bar, the separate proof run and the hard
stop, and asks for changes to the two tightenings, plus two refinements. I reproduced both of
its probes before changing anything. All four changes are made here: a literal reason prefix
replaces the regex; the additive example's `except` is narrowed; a proof is bound to its
inputs and not repeated; and an unavailable proof run is told apart from an observed pass.
One case Codex's answer does not cover is marked as mine under decision 6.

**Summary.**
- Part A adds paths that MUST change (`must_change`) beside the paths that MAY change
  (`scope`). The controller checks both from the tree diff, with no model.
- Part B makes registration refuse a milestone chain unless every step has a declared change,
  a falsifier and a rollback path.
- Neither recorded incident would have been caught by Part A (see "Evidence"). My
  recommendation is to park Part A's build until an observation justifies it, and to take one
  piece of Part B now, because the spec already asks for it. Codex's review agrees on both.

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

**2. An explicit falsifier.** A registered check that fails while the step is not done, and
is shown to fail on the tree the step starts from.

The first version of this proposal proved every milestone's falsifier on the chain's pinned
base, at registration. Codex's review showed the hole in that, and I agree with it:

- Suppose milestone 1 accidentally delivers milestone 2's behaviour. Milestone 2's check was
  red on the pinned base and is green on milestone 1's accepted tree.
- The worker submits that same tree for milestone 2. Its checks pass. Nothing changed, so
  nothing is outside scope. Under plan 5's rule it is accepted, and no work was done.
- A proof on the pinned base cannot see this. A proof on the preceding accepted tree can.

The mechanics, as Codex proposed them and as I checked them against plans 1, 2 and 5:

- **Frozen at registration, for every milestone:** the check file at its hash, its `test_id`,
  and its intended failure (`expected_outcome: "failed"` and a literal `reason_prefix`, which
  replaces plan 1's regex `message_pattern`; see the failure bar below). This is plan 1's
  `reproduction` schema with that one change, and the registration hash covers it. The gate checks that
  each milestone has one.
- **Milestone 1 is proved at registration,** on the chain's pinned base, as plan 1 does for a
  package today. It must fail by assertion for the stated reason (the bar below). An import or
  setup `error` does not count (D4), and the registration is refused.
- **Each later milestone is proved once, when its predecessor is accepted,** on the
  predecessor's accepted tree, before the next step is dispatched. The frozen check must fail
  there for the stated reason.
  - If it fails as intended, the chain status names the next milestone, as today.
  - If it already passes, the chain stops and the operator is told why. If the run gives no
    usable result, admission stays closed and the same proof may be run again. The outcomes
    are set out under "How the separate run is requested and recorded" below. In every case
    no worker attempt is charged, and the predecessor's acceptance stands, because its own
    checks passed.
- **Where the later proof runs: its own controller run.** Two options:
  - *Bundled.* The `verify` job that tests the predecessor's candidate also runs the next
    milestone's frozen check on the same tree. This was my first recommendation, as the
    cheapest.
  - *Separate.* After the predecessor is accepted, a controller run of its own proves the next
    milestone's check on the recorded accepted tree, and posts its own record.
  - **Gemini's position: separate,** "so an M2 anomaly can never muddy M1's acceptance."
  - **My recommendation: separate, changed from bundled.** Checked against plan 2, Gemini's
    concern has a concrete mechanism. `verify` has one job budget and one results artifact,
    and `publish` posts `error` if the artifact does not cover exactly the expected check ids.
    A milestone 2 check that hangs or crashes the container would spend milestone 1's budget
    or spoil its artifact, and milestone 1's outcome would become unavailable through no
    fault of its candidate. A separate run cannot do that. It is also cheaper in checks than
    I first said: once per accepted milestone, not once per attempt. It costs three job
    startups per accepted milestone.
  - Codex has not given a view on this sub-question.
- **How the separate run is requested and recorded.** Proposed, and not yet reviewed by
  anyone:
  - It is a mode of the controller workflow with the same `admit` guard. Its inputs are the
    chain and the milestone to prove. It takes the tree from the ledger's record of the
    predecessor's acceptance, never from the request.
  - Anyone who can submit may request it, through the relay. The request carries no trust: it
    names no tree and no result. A worker has the incentive to request it, because `admit`
    refuses every submission for a milestone whose proof is not recorded.
  - **A proof has an identity** (Codex's refinement): the sha256 of the chain's registration
    hash, the milestone, the check's file hash and `test_id`, and the predecessor's accepted
    tree. The controller computes it; the request does not supply it.
  - It posts `prefrontal/falsifier/<chain>/<milestone>` on the chain's anchor commit, with
    the proof identity in the description. It posts nothing on the predecessor's carrier
    commit and touches no receipt.
  - **Four outcomes** (Codex's refinement, and one case of mine):
    - *Proved* (`success`): the check failed as intended. Submissions for the milestone are
      admitted.
    - *Refuted* (`failure`): JUnit records the test as passed. This is the confirmed pass.
      The chain stops, and a new registration is needed.
    - *Unavailable* (`error`): there is no usable result. The runner crashed, the container
      was killed, or no JUnit record exists for the `test_id`. Admission stays closed. The
      identical proof may be run again, within the chain's ceiling. There is no operator
      override and no change to the frozen check. This mirrors plan 2's D5 and D6.
    - *Observed, but not as intended* (`failure`, with its own reason): the check ran and the
      result is neither a pass nor the intended failure: an `<error>`, a failure from another
      exception, or a message without the prefix. **Codex's answer does not cover this case;
      this is my reading.** Running the identical proof again would give the same result, so
      a retry does not help. I propose it also stops the chain, with a reason that says
      "unresolved" and not "already passes", so a broken check is never read as a finished
      step.
    - A check killed at its deadline follows plan 2's open question 2 (how a timeout counts).
  - **A proof is not repeated** (Codex's refinement). The proof mode's `admit` refuses a
    request whose proof identity already has a run in flight (a pending record) or a
    conclusive record (proved, refuted, or observed). Only an unavailable proof may run
    again. The task's concurrency group already keeps two runs from overlapping.
  - Its job intervals count toward the chain's CI minutes. It charges no attempt. A refused
    request still costs its `admit` job's time, as a refused submission does today (plan 7,
    X10). So repeated requests can spend the budget only at that rate, not at the rate of a
    full run.
  - "Before dispatch" then means: before any submission for that milestone is admitted. The
    controller cannot stop a worker from starting to type. It can refuse to test or charge
    the work.
- **The stop.** Plan 5 has stops and no hold. A refuted proof is a stop with its own reason
  ("stopped: next milestone's falsifier already passes"), resumed by a new chain registration
  based on the accepted tree. That matches decision 4 (no override). An unavailable proof is
  not a stop: admission stays closed until the same proof is run to a conclusive result. A
  lighter hold that the operator can release is a new kind of record and would need its own
  design.

**The failure bar: an assertion, for the stated reason, checked mechanically.** (Gemini's
read, point 4.) A non-zero exit code is not enough, and neither is plan 1's `failed` outcome
alone. A falsifier counts as "failed as intended" only when all of these hold in the JUnit
record for its `test_id`:

1. the test case has a `<failure>` element, not an `<error>`, and was not skipped or missing;
2. the element's `message` starts with `AssertionError: `;
3. the first line of the rest starts with the registered `reason_prefix`, compared as a
   literal string.

`reason_prefix` replaces plan 1's regex `message_pattern` for the pilot. Registration refuses
one that is empty, only whitespace, or contains `\n` or `\r`. Any other result (a pass, an `<error>`, a `<failure>`
from another exception type, a message without the prefix) is not a proof.

**Why a literal prefix and not a regex** (Codex's change, which I checked). The earlier text
refused a pattern that "matches the empty string". Codex showed that is not enough, and my
run agrees. With Python's `re.search`:

| Pattern | Matches the empty string | On the unrelated message `totally unrelated` |
| --- | --- | --- |
| `(?=.)` | no | matches, span `(0, 0)` |
| `.` | no | matches, span `(0, 1)` |
| `^` | yes | matches, span `(0, 0)` |
| `x*` | yes | matches, span `(0, 0)` |

`(?=.)` passes the old rule and still matches anything, with a zero-width match. Codex's
first remedy was to require the match to consume text. The second row shows that does not
close it either: `.` consumes one character and matches every non-empty message. No rule on
the pattern's form makes a regex meaningful. So I take Codex's simpler pilot alternative, a
registered literal prefix such as `PF-M2: `. It cannot match by accident, and it is trivial
to check. It can still be a one-letter prefix or describe the wrong behaviour. Codex says the
same: "The operator still judges whether the reason describes the behavior."

**What pytest records.** Run on 2026-11-21 in a scratch directory outside the repository,
pytest 9.1.1, Python 3.13.18, `python -m pytest -q --junitxml=out.xml`:

| Test | JUnit element | `message` begins |
| --- | --- | --- |
| `assert 1 == 2, "widget count must be 2"` | `<failure>` | `AssertionError: widget count must be 2` |
| An `AttributeError` in the test body | `<failure>` | `AttributeError: 'object' object has no attribute 'nope'` |
| `raise RuntimeError("boom")` in the test body | `<failure>` | `RuntimeError: boom` |
| An `import` of a missing module inside the test body | `<failure>` | `ModuleNotFoundError: No module named ...` |
| A fixture that raises | `<error>` | `failed on setup with "RuntimeError: setup boom"` |
| An `import` of a missing module at the top of the test file | `<error>` | `collection failure` |

- So `failed` cannot tell an assertion from a crash in the test body. All four body cases are
  `<failure>`, and the process exits 1 for each. The coordinator predicted this; the run
  confirms it.
- The element carried no `type` attribute in this run. The exception class appears only as
  the start of `message`. That is why condition 2 reads the message.
- A top-level import of a missing module did more than fail one test. pytest stopped at
  collection, exited 2, and recorded no other test from a second file in the same run. For a
  controller that runs several checks in one pytest process, one such file hides the rest.
- Limits of this evidence: one pytest version, one platform. The `ExceptionClass: ` prefix is
  pytest's formatting, not a documented contract, so the controller's pinned environment needs
  a unit test that pins it. I did not test a bare `assert` with no message; the bar requires a
  registered reason prefix, so that form cannot pass condition 3 by design.

**Writing a falsifier for an additive milestone.** (Gemini's read, point 4.) An additive
milestone introduces a module or symbol that the predecessor tree does not have. A natural
test imports it at the top and is then a collection error, which is unresolved, not a
failure. The proposed rule for the author of the check:

- Import nothing at module level that the predecessor tree lacks.
- In the test body, look the thing up without raising, then assert on the result with the
  registered message. For a module: `importlib.util.find_spec(name)`. For a symbol:
  `getattr(module, name, None)`.
- Treat only the absence of the named module, or of one of its parent packages, as absence.
  Any other import failure must stay an import failure (Codex's change, below).
- Put the behavioural assertion after the presence assertions, with a message that starts
  with the same `reason_prefix`.

```python
import importlib, importlib.util

def _spec(name):
    try:
        return importlib.util.find_spec(name)
    except ModuleNotFoundError as exc:
        missing = exc.name
        if missing and (name == missing or name.startswith(missing + ".")):
            return None   # the module itself, or a parent package, is absent
        raise             # anything else is a broken environment, not absence

def test_new_fn():
    assert _spec("oldmod") is not None, "PF-M2: module oldmod is missing"
    mod = importlib.import_module("oldmod")
    fn = getattr(mod, "new_fn", None)
    assert fn is not None, "PF-M2: oldmod.new_fn is missing"
    assert fn(2) == 4, "PF-M2: new_fn(2) must be 4"
```

Tried in the same scratch setup, with the reason prefix `PF-M2: `:

| Tree | Result | Under the bar |
| --- | --- | --- |
| Predecessor: `oldmod` has no `new_fn` | `<failure>`, `AssertionError: PF-M2: oldmod.new_fn is missing` | failed as intended |
| Wrong implementation: `new_fn(2)` returns 3 | `<failure>`, `AssertionError: PF-M2: new_fn(2) must be 4` | still failing, as it should |
| Right implementation | passed | passes |
| `oldmod` exists but crashes on import | `<failure>`, `ModuleNotFoundError: ...` | unresolved, not a proof |
| A missing module `newpkg_mod`, by `find_spec` | `<failure>`, `AssertionError: PF-M2: module newpkg_mod is missing` | failed as intended |

Three things the trials showed that the rule has to carry:
- `find_spec("nopkg.sub")` raised `ModuleNotFoundError` when the parent package was missing.
  It did not return `None`. So a dotted name needs the `try` in `_spec` above. With it, the
  same case gave `AssertionError: PF-M2: nopkg.sub is missing`.
- **The `except` must be narrow.** My first `_spec` caught every `ModuleNotFoundError`. Codex
  found the fault: with an existing parent package whose `__init__` imports an unavailable
  dependency, `find_spec("present_pkg.child")` raises `ModuleNotFoundError` naming the
  dependency, and the broad catch turned that broken environment into the registered "module
  is missing" assertion, which the bar would count as proof. I reproduced it, then ran the
  narrowed version above:

  | Lookup | Broad catch (old) | Narrow catch (above) |
  | --- | --- | --- |
  | `present_pkg.child`, parent imports a missing dependency | `AssertionError: PF-M2: ... is missing` (a false proof) | `ModuleNotFoundError: No module named 'missing_dep_qq'` (not a proof) |
  | `nopkg.sub`, parent absent | assertion | `AssertionError: PF-M2: module nopkg.sub is missing` |
  | `nopkg`, absent | assertion | `AssertionError: PF-M2: module nopkg is missing` |
  | `okpkg.leaf`, parent present, leaf absent | not run | `AssertionError: PF-M2: module okpkg.leaf is missing` |
  | `okpkg`, present | not run | passed |

  The narrow catch reads `ModuleNotFoundError.name`. That attribute is documented, but a
  loader can raise without setting it; the code then re-raises, which fails safe.
- My first trial reported the right implementation as still failing. The cause was a stale
  `__pycache__` file from the wrong implementation, written in the same second with the same
  size. That was my scratch setup, not the rule. It does say something about the controller:
  run checks with bytecode writing off, or on a freshly materialized tree. Plan 2's read-only
  container already gives the second.

What is mechanical here and what is not: the bar is checked on the result, so a check that
breaks the authoring rule shows up as unresolved, at registration for milestone 1 and at the
predecessor's acceptance for later ones. Nothing inspects the check's source. Whether the
presence assertions and the behavioural one together describe the step is the operator's
review.

**This is an exception to plan 1's timing, and it should be stated as one.** Plan 1 proves a
reproduction before registration. Under this proposal, for milestones after the first, the
check is frozen at registration and the proof is deferred to the controller. Amendments 1.3
and 5.4 say so. It is also an exception to the spec's "written and proved the same way as a
bug-fix package".

What this does not check:
- That the check fails for a *wrong* implementation of the step. It is only shown to fail when
  the step is absent. A wrong step that passes it is the spec's case S2. Whether the falsifier
  is sharp enough rests on Joshua's review.
- The proof runs on a tree a worker produced. The spec's residual risk applies: a candidate
  that subverts its test process can forge results.

Two things dropped from the first version, both on Codex's points:
- **Distinct test ids across milestones.** Codex: "distinct test ids alone establish little".
  I agree. A renamed copy of a test passes that check, and the proof on the accepted tree
  already catches a shared falsifier, because it would pass after the earlier milestone.
- **"Later checks must fail by assertion on the pinned base."** No longer needed. A milestone 2
  check may import what milestone 1 builds, because it is first run on milestone 1's tree.

One consequence remains. A step with no behaviour change (a refactor) has no failing-first
check. Under this gate it cannot be its own milestone. It has to ride inside a milestone that
has one.

**3. A bounded rollback path.** A way to undo the step, with a stated limit.
- In a chain, the state Prefrontal governs is a tree. The rollback of milestone k is "resume
  from milestone k-1's accepted tree", or from the pinned base before the first acceptance.
  The ledger already records that tree (plan 5,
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

**A case the envelope would catch, on paper only.** The no-op case in Part B item 2 (milestone
1 delivers milestone 2's behaviour, and the same tree is submitted again) would also fail a
non-empty `must_change`. It is a constructed case from Codex's review, not a recorded
incident, and the falsifier proof catches it without the envelope. So it is not a measured
need for Part A.

Part B's falsifier requirement is different. The spec already says each milestone has "its own
checks, written and proved the same way as a bug-fix package". Plan 5 does not say how the
registration gate proves them for a chain. Part B item 2 fills that gap, with one stated
exception to the spec's wording (later milestones are proved at run time). This is my reading
of the spec, not a ruling.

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
>   non-empty `must_change`, a frozen reproduction (check file hash, `test_id`, intended
>   failure) and a `rollback`

The reproduction part of `validate_chain` stands apart from Part A. If Part A is parked, the
`must_change` part drops out, and under decision 7 (b) so does `rollback`.

**1.3 Registration gate.** Current:

> It checks hashes and transitions, then runs the reproduction on `base_revision` and checks the intended reason.

Would become:

> It checks hashes and transitions, then runs the reproduction on `base_revision` and checks
> the intended reason. For a chain, it applies `validate_chain`, then runs the first
> milestone's reproduction on the chain's pinned base and checks its intended reason. A chain
> that fails either is refused.
>
> **Exception for later milestones.** The reproductions of milestones after the first are
> frozen at registration but not proved there. The controller proves each one on its
> predecessor's accepted tree, when that predecessor is accepted (plan 5). Until then that
> milestone's proof is unresolved, and no submission for it is admitted.

**1.3a Interfaces, `reflection/reproduce.py`.** This applies to every reproduction, a
single-step package's included (decision 8). It stands apart from Part A. Current:

> - `check_intended_reason(outcome, message, expected) -> list[str]`: only `failed` with a matching message counts. A setup or import `error` does not.

Would become:

> - `check_intended_reason(outcome, message, expected) -> list[str]`: only `failed` counts,
>   and only when the failure message starts with `AssertionError: ` and the first line of the
>   rest starts with the literal `reason_prefix`. A failure from any other exception type does
>   not count. A setup or import `error` does not.

In the `package.json` interface, the current line

> - `reproduction`: `test_id`, `expected_outcome: "failed"`, `message_pattern` (a regex)

would become

> - `reproduction`: `test_id`, `expected_outcome: "failed"`, `reason_prefix` (a literal
>   string the assertion message must start with)

and `validate_package` rejects a `reason_prefix` that is empty, only whitespace, or contains
`\n` or `\r` (Gemini's note, adopted by the ruling).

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

The context name stays, so readers of today's status keep working.

**One line of plan 2 is changed in this pull request, apart from the proposal.** Plan 2's
amendment listed the statuses that "keep their contexts" as admission, run-record,
rule-acceptance and stop. It left out the scope status, which the plan body has `publish` post.
Codex's review asked for the fix, and the coordinator said no other session is editing plan 2.
The gap exists whether or not the envelope is built. Before:

> - The admission, run-record, rule-acceptance and stop statuses described below keep their
>   contexts, and are posted by the App.

After:

> - The admission, run-record, scope (`prefrontal/scope/<task>`), rule-acceptance and stop
>   statuses described below keep their contexts, and are posted by the App.

This edit rests on Codex's review and the coordinator's relay, not on Joshua's words. It adds
no behaviour the plan body does not already have. If Joshua does not want it, it can be dropped
from this pull request without touching the proposal.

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

**5.4 Controller integration, a new step 4, and one more refusal in step 1.** Stands apart
from Part A (decision 5).

> 4. **Proving the next falsifier.** After a non-final milestone is accepted by rule, a
>    separate controller run proves the next milestone's frozen reproduction on the accepted
>    tree, read from the ledger. It posts `prefrontal/falsifier/<chain>/<milestone>` on the
>    anchor commit, with the proof's identity (registration hash, milestone, check identity,
>    predecessor tree). The outcomes:
>    - Failed by assertion for the stated reason: `success`. The chain status names the next
>      milestone.
>    - The test passed: `failure`. The chain status is "stopped: next milestone's falsifier
>      already passes".
>    - No usable result (a runner crash, no JUnit record): `error`. Admission for the next
>      milestone stays closed, and the identical proof may be run again within the ceiling.
>    - The check ran, and the result is neither a pass nor the intended failure: `failure`.
>      The chain status is "stopped: next milestone's falsifier unresolved".
>
>    A request for a proof that is in flight, or already conclusive, is refused at `admit`.
>    The run charges CI minutes and no attempt. It posts nothing on the accepted milestone's
>    carrier commit and changes no receipt.

(The first version of this amendment bundled the proof into the predecessor's `verify`. See
Part B item 2 for why it changed.)

And in step 1, `admit` refuses a submission for a milestone whose falsifier proof is not
recorded as failed-as-intended. No check runs and no attempt is charged.

This is the exception to plan 1's timing (amendment 1.3), stated on plan 5's side.

**5.5 A new paragraph after "Stops are persistent".**

> **An envelope mismatch does not stop the chain.** A submission whose checks pass but whose
> envelope does not match gets no rule acceptance. It is charged as an attempt like any
> admitted submission. The chain status says "not accepted by rule: envelope mismatch" and
> names the unmet entries. The worker may submit a corrected tree within the milestone's
> budget.

**5.6 Tests table.** New rows, listed under "Tests" below.

### The spec

The brief names plans 1, 2 and 5. Those plans implement the spec, so three places in the spec
would also need Joshua's amendment. I list them so the cost is visible:
- The acceptance package table has eight parts and a "Scope" row. `must_change` extends that
  row or adds a ninth part.
- "Longer runs", step 2 and the "Intermediate milestones" decision: "no changed file falls
  outside that milestone's own scope".
- "Runner and environment requirements": "Scope is the one enforced check."

Codex's position is that these three can stay parked with Part A. I agree.

The falsifier rule (decisions 5 and 6) touches three more passages. They are not parked if
those decisions are accepted. Gemini's advice, as relayed, is to leave the spec untouched in
this pull request and list the exact diff for Joshua's sign-off. This is that diff, against
`docs/spec/Pilot acceptance layer.md` on `origin/main` at `3f8fb72`. It is not applied.

```diff
@@ Longer runs: milestone chains, step 1 (line 102)
-1. **Plan.** The operator approves an ordered list of milestones once. Each has its own checks, written and proved the same way as a bug-fix package. The final milestone holds the objective's checks.
+1. **Plan.** The operator approves an ordered list of milestones once. Each has its own checks, written and frozen the same way as a bug-fix package. The first milestone's reproduction is proved on the pinned base before registration. Each later milestone's reproduction is proved by the trusted runner on the preceding accepted milestone's tree, before any submission for it is admitted. If that run shows the check already passing, or failing in any way other than for the intended reason, the chain stops and the operator is notified. If the run gives no usable result, nothing is admitted for that milestone and the same proof is run again within the run's ceiling; that is not a stop. The final milestone holds the objective's checks.
@@ The acceptance package (line 124)
-| Reproduction check | Must fail on the base revision for the intended reason. The expected failure is recorded, and a setup or import failure doesn't count |
+| Reproduction check | Must fail on the base revision for the intended reason: an assertion failure whose message starts with the recorded reason. The expected failure is recorded. A setup or import failure doesn't count, and neither does a failure from any other exception. In a chain, a later milestone's base is the preceding accepted milestone's tree |
@@ Before any build, implementation defaults (line 373)
-| Intended reason | A test id, a failed outcome, and a message pattern, checked on the base during the package's CI |
+| Intended reason | A test id, a failed outcome that is an assertion failure, and a non-empty literal reason the assertion message starts with. Checked on the base during the package's CI; for a chain's later milestones, checked by the trusted runner on the preceding accepted milestone's tree |
```

The line numbers are from that commit. The wording is mine and is for Joshua to change.

Codex's review of `d96db02` found that the first wording of the step 1 line stopped the chain
whenever the check "does not fail for the intended reason", which would also have stopped it
on a crashed proof run and removed the retry that Part B and amendment 5.4 allow. The line
above now separates the two. It still stops the chain on an observed result that is neither a
pass nor the intended failure. That is the case marked as mine under decision 6; if Joshua
decides otherwise, this line changes with it.

## Tests

No new case ids are added to the shared table. Rows fit existing ids where they can.

| Case | Plan | Test |
| --- | --- | --- |
| D1 | 2 | A valid fix that changes every declared path: the receipt's `envelope.match` is true and both lists are empty |
| D3 (registration half) | 1 | Editing `must_change` in a registered package or chain on a pull request to main fails the gate. The hash covers it |
| D4 | 1 | A chain whose first milestone's reproduction passes, errors on import, or fails without the registered reason prefix on the pinned base: the chain registration is refused |
| D4 (not an assertion) | 1 | A reproduction that fails in the test body with an `AttributeError`, a `RuntimeError` or an in-body `ModuleNotFoundError`, even with text the pattern would match: refused. JUnit records each as a failure, so the test pins that the outcome alone is not enough. Applies to single-step packages too |
| D4 (reason prefix) | 1 | A `reason_prefix` that is empty, only whitespace, or contains `\n` or `\r` is rejected by `validate_package`. A failure whose message contains the prefix later in the line, but does not start with it, does not count |
| D4 (additive) | 1 | A falsifier written by the additive rule, on a tree missing the module or the symbol: it fails by assertion with the registered message and counts. The same check with a top-level import of the missing module is a collection error and does not count |
| D4 (additive, missing ancestor) | 1 | The looked-up module's parent package is absent: the check fails by assertion with the registered message, and counts. Requested by Codex |
| D4 (additive, broken parent) | 1 | The parent package exists but its import raises `ModuleNotFoundError` for an unrelated dependency: the check fails with that error, not the registered assertion, and does not count. Requested by Codex |
| (unit, format) | 1, 2 | In the controller's pinned environment, an assertion with a message is recorded with a `message` starting `AssertionError: `. If a pytest upgrade changes that, this test fails before any proof is misread |
| C1 (next falsifier already passes) | 2, 5 | Milestone 2's frozen check fails on the chain's pinned base but passes on milestone 1's accepted tree. After milestone 1 is accepted, the proof run reports milestone 2's falsifier as already passing, the chain stops and the operator is told, before any milestone 2 submission is admitted. Milestone 1's acceptance stands. A submission of the same tree for milestone 2 is refused at `admit`, no check runs, and no attempt is charged. Requested by Codex's review |
| C1 (next falsifier unresolved) | 2, 5 | The same, with milestone 2's check erroring on import, or failing without the reason prefix, on milestone 1's accepted tree: recorded as unresolved, with a reason that differs from "already passes"; no submission is admitted and no attempt is charged |
| C1 (proof unavailable) | 2, 5 | The proof run crashes with no JUnit record: the status is `error`, admission stays closed, the chain is not stopped, and a second run of the identical proof is admitted. When that run proves the falsifier, submissions are admitted. Codex's refinement |
| C1 (proof not repeated) | 2, 5 | A second request for a proof that is in flight, or already proved, refuted or unresolved, is refused at `admit`: no check runs, and only the `admit` job's time is charged. The proof identity changes if the registration, milestone, check or predecessor tree changes. Codex's refinement |
| C1 (proof isolation) | 2, 5 | Milestone 2's frozen check hangs, or crashes its container, during its proof run. Milestone 1's receipt, anchor and rule acceptance are unchanged, and nothing new is posted on milestone 1's carrier commit. The proof is recorded as unavailable. Gemini's point |
| C1 (next falsifier proved) | 2, 5 | Milestone 2's check fails as intended on milestone 1's accepted tree: the chain status names milestone 2, and its submissions are admitted |
| D9 | 1 | A changed `must_change` is a new registration with `supersedes`. The old entry and files are untouched |
| S2 | 2 | A wrong fix that passes every check and changes the declared paths: `envelope.match` is true. The receipt names only the checks and the envelope, and claims nothing about correctness |
| C1 | 5 | Milestone 1 passes its checks and its envelope matches: accepted by rule, as today |
| C1 (unmet) | 5 | Milestone 1 passes its checks but one `must_change` glob matches no changed path: no rule acceptance, the chain does not advance, the attempt is charged, and `unmet` names the glob |
| C3 (stale) | 5 | Unchanged: a stale second tree is refused before any envelope is computed |
| (unit, scope) | 2 | Added, deleted, mode-only and blob changes each count as changed. A rename counts as one deletion and one addition. A path only an earlier milestone changed does not satisfy a later milestone's `must_change` |
| (unit, both ways) | 2 | A tree with one out-of-scope path and one unmet glob reports each in its own field. A path that meets `must_change` but is outside `scope` is still listed in `outside_scope` |
| (unit, envelope) | 1 | Each of the four envelope checks rejects its own bad input: a duplicate or oversized entry, a literal outside scope, a wildcard matching a base path outside scope, an entry under `.prefrontal/` |
| (unit, gate) | 1 | A chain is refused when any milestone lacks `must_change`, a frozen reproduction, or `rollback` |
| (unit, rollback) | 5 | The restart point (the last accepted tree, or the pinned base before the first acceptance) is fetchable while the chain is open |
| (size) | 1, 2 | 20 globs of 200 characters, all unmet, and 5,000 out-of-scope paths: the receipt stays under 60,000 characters and `outside_scope_count` is 5,000 |
| (isolation) | 2 | The envelope in the receipt equals `admit`'s output even when `verify`'s results artifact carries a different one |

Plan 7's harness fixture would need two more seeded trees: one for C1 (unmet) that passes
milestone 1's checks without touching a declared path, and one for C1 (next falsifier already
passes) where milestone 1's tree also makes milestone 2's check pass.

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
- **Falsifier proofs.** One reproduction run on the pinned base at registration, for the first
  milestone. Then one controller run per accepted non-final milestone: three job startups and
  one check. Those count toward the chain's CI minutes.
- **Operator attention at registration.** Per milestone: read and approve a `must_change`
  list and a rollback line, beside the scope he already approves. Goal 5 counts minutes of his
  attention, so this would be timed on the first chain registration.
- **A stopped chain.** When a later falsifier already passes, or is unresolved, the chain
  stops and needs a new registration. That is the intended catch, and it is also the cost of a badly cut plan.
- **Cost of a wrong envelope.** One new registration, and for a chain a restart from the last
  accepted tree. How often this happens is unknown. It is the cost most likely to matter.
- **Build cost.** One function and one receipt field in plan 2, two validators in plan 1, one
  widened condition in plan 5, twenty-seven test rows, and two harness fixture trees. The falsifier part alone is one validator, a tighter `check_intended_reason`, one controller run mode with its status, and thirteen test rows.
- **Spec amendments.** Three places, listed above.

## Open decisions for Joshua

None is decided. The positions below are this file's proposed positions. They come from
Codex's review of `f1d31b2`, with two tightenings from Gemini's read (in decisions 5 and 8).
Both reached me through the coordinator, which reports that Joshua pasted them and said he
largely agrees with Gemini's read. That is not a ruling, and "largely" leaves room: any
position here may be the one he does not agree with. Each decision keeps its options, where I
started, and where I changed. I checked each position against the plans and the spec, and the
two tightenings by experiment. I disagree with none. Gemini's later advisory input is shown
under decision 6. Codex's written answer on the pull request (comment 7058155721) is shown
under decisions 5, 6 and 8; Gemini has not seen the changes that answer led to.

1. **Build Part A now, record only, or park it?**
   - (a) Park. Keep this file as the design. Reopen on a recorded observation.
   - (b) Record only. Add `must_change` and the receipt field. The rule ignores it.
   - (c) Build in full, with the rule change.
   - **My recommendation: (a).** It has no measured need, and the experiment data cannot
     separate right from wrong candidates with it.
   - **Codex: (a), and not (b).** Reopen "when a handoff passes despite omitting a file the
     operator had identified before the work".
   - Where we differ: I first offered (b) as a cheap way to get data. I withdraw that. Record
     only still costs the operator's attention at every registration and a schema change, for
     a check with no recorded case. Codex's reopening test is also stricter than mine: it
     needs the file to have been named *before* the work, which rules out hindsight. I adopt
     it. My second trigger (the after-run review finds a no-op step) is kept only as a prompt
     to look, not as evidence.

2. **Literal paths only, or globs?**
   - (a) Globs, same syntax as `scope`.
   - (b) Literal paths only.
   - (c) Defer until the first motivating case.
   - **Codex: (c).**
   - **My recommendation: (c), changed from (a).** With Part A parked there is nothing to
     decide yet, and the first real case will show which is needed. The sections above keep
     globs as the worked example only.

3. **Does an envelope mismatch make the receipt `failure`?** This is plan 2's open question 5.
   - (a) No. The receipt state reports the registered checks. Scope is its own field and
     status.
   - (b) Yes, for both directions.
   - (c) Yes for out-of-scope, no for an unmet declared change.
   - **My recommendation: (a).** The spec says "The scope report travels with the receipt".
     `failure` today means a registered check failed.
   - **Codex: (a),** stated more sharply: keep the check outcome and the scope status
     separate; automatic advancement needs both to pass; and a consumer reading only the
     receipt conclusion cannot infer acceptance.
   - We agree. Codex adds that this answer is useful for the existing scope check today,
     whether or not the envelope is built. I agree with that too: plan 2's question 5 can be
     ruled on its own. Plan 5's rule already needs both. The cost stands: if the receipt check
     run becomes a required check for merging, an out-of-scope change alone would not hold a
     merge, so readers must look at both.

4. **What does "waits for the operator" mean for an intermediate mismatch?**
   - (a) No override. The worker fixes the tree within budget, or the chain stops. A wrong
     scope or envelope is a requirement change: a new registration (D9).
   - (b) Add an operator act that accepts the mismatching milestone.
   - **My recommendation: (a) for the pilot. Codex: (a).** We agree.

5. **Take the falsifier requirement (Part B item 2) now, apart from Part A?**
   - (a) Yes. Amend plans 1 and 5 as in amendments 1.2, 1.3 and 5.4.
   - (b) No. Leave it to the chain handoff.
   - **My recommendation: (a). Codex: (a),** as a per-milestone behavioural falsifier: freeze
     the check, its identity and its intended failure at registration; require an assertion
     failure for the stated reason; an import or setup error leaves the proof unresolved.
   - We agree. On Codex's point I dropped the distinct-test-id check. It is my reading of the
     spec that this fills a gap, so it needs your word.
   - **Tightened by Gemini's read:** the assertion failure is checked mechanically, not by exit
     code, and an additive milestone has a stated way to write its falsifier. Both are in Part
     B item 2, with the pytest runs behind them. I agree. The runs show the tightening is
     needed: pytest records a crash in a test body as a failure, the same as an assertion.
     One caution of mine: the check reads pytest's message prefix, which is not a documented
     contract, so it needs the pinning test in the tests table.
   - **Codex, in its written answer on the pull request: agree with changes, on both.** A
     literal reason prefix instead of a regex that could match with zero width; and a narrow
     `except` in the additive example, so a broken environment is not counted as absence. I
     reproduced both faults and made both changes. Codex notes it did not rerun the pinned
     pytest format test. Gemini has not seen these two changes.

6. **Which tree proves a later milestone's falsifier?**
   - (a) The chain's pinned base, at registration, for every milestone.
   - (b) The preceding accepted tree, when the predecessor is accepted and before the next
     step is dispatched. The first milestone is still proved on the pinned base at
     registration. Every check is frozen at registration either way.
   - **Codex: (b).**
   - **My recommendation: (b), changed from (a).** I first chose (a) to keep the proof at
     registration. Codex's case shows what (a) misses: milestone 1 delivers milestone 2's
     behaviour, and an unchanged tree then passes milestone 2 in scope. I checked it against
     plan 5's four conditions and plan 3's submission id, and it holds: the same tree under a
     new milestone is a new submission, and all four conditions pass. (b) costs one controller
     run per accepted non-final milestone, and it moves part of plan 1's proof into the
     controller. That exception is stated in amendments 1.3 and 5.4.
   - **Sub-question 1: where the later proof runs.** Inside the predecessor's `verify`, or as
     its own controller run. **Gemini: its own run. My recommendation: its own run, changed
     from the same `verify`.** **Codex: agrees,** with a refinement I have adopted: bind the
     proof to the registration, milestone, check identity and predecessor tree, and do not
     repeat a proof that is in flight or conclusive. Reasons are in Part B item 2.
   - **Sub-question 2: what an unproved falsifier does.** A stop, resumed only by a new
     registration, or a lighter hold the operator can release. **My recommendation: a stop.
     Gemini: agrees** — a hard stop, no worker attempt charged, re-registration required.
     **Codex: agrees for a confirmed pass,** and asks that an unavailable run (a crash, no
     usable JUnit) not be treated as one: admission stays closed and the identical proof may
     be retried within the budget. I have adopted that.
   - **One case is still open between us.** The check runs and the result is neither a pass
     nor the intended failure (an `<error>`, another exception, no reason prefix). Codex's
     answer does not say. A retry would repeat the result. I propose a stop with the reason
     "unresolved". No one else has given a view on it.

7. **Is the rollback requirement a field, or a stated invariant?**
   - (a) A `rollback` field per milestone, as in "New fields".
   - (b) No field. Plan 5 states the invariant, and a test checks it.
   - **My recommendation: (b). Codex: (b),** with the invariant spelled out: tree only; the
     restart point is the last accepted tree, or the pinned base before the first acceptance;
     a test checks it remains fetchable; resuming needs a new registration.
   - We agree, and I take Codex's wording. If you choose (b), the `rollback` lines in
     amendments 1.2 and 5.1 and the examples drop out, and plan 5 gains that sentence.

8. **Does the gate apply to single-step packages too?**
   - (a) Chains only.
   - (b) Also single-step packages.
   - **My recommendation: (a). Codex: (a),** because a single-step package already has a
     failing-first reproduction requirement. We agree.
   - **Added by Gemini's read:** that single-step requirement must meet the same failure bar
     as decision 5: an assertion for the stated reason, with a non-empty literal reason. I
     agree, and Codex's written answer agrees.
     Amendment 1.3a applies the bar to every reproduction. This part changes plan 1 for
     single-step packages even with the chain gate off them.

9. **If Part A is ever built: where is the envelope computed?**
   - (a) In `admit`, from tree objects, as in amendment 2.5. `publish` reports it.
   - (b) In `publish`.
   - (c) In `verify`.
   - (d) Defer with Part A.
   - **Codex: (d),** and (a) if it earns its place.
   - **My recommendation: (d), changed from (a).** Same design, decided later. Nothing needs
     ruling while Part A is parked.

**What is left to rule on now, if you park Part A:** decision 3 (for today's scope check),
decisions 5 and 6 (the falsifier, with its failure bar), decision 7 (the rollback invariant),
the single-step failure bar under decision 8, and whether the plan 2 line fix in this pull
request stays. Of the nine decisions, only 1, 2 and 9 are parked. Decision 4 applies to
today's scope mismatches, and decision 8 is an active choice, (a), together with amendment
1.3a. (Corrected from "Decisions 1, 2, 4, 8 and 9 then need only park", on Gemini's note.)
