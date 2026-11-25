# Plan 1: Acceptance package and registration

## Goal

Define the acceptance package and register it on the protected branch with hashes, so that it can't change once frozen. Before registration, prove that the reproduction check fails on the base revision for the intended reason.

## Amendment: the falsifier bar and chain registration (ruling 2026-11-21)

Joshua ruled on 2026-11-21 on the change-envelope and plan-gate proposal
([proposal-change-envelope-and-plan-gate.md](proposal-change-envelope-and-plan-gate.md));
his words are in [rulings.md](../rulings.md). This plan now carries decisions 5, 6 and 8 of
that proposal: a reproduction counts only as an assertion failure for a registered literal
reason, for every package; a chain's first milestone is proved at registration; and later
milestones are frozen here and proved by the controller (plan 5). The change envelope
(`must_change`) is parked and is not part of this plan.

## Amendment: open questions 1 to 4 (2026-11-25, delegated)

Open questions 1 to 4 below were decided under the delegation of 2026-11-25 ([operator-delegation.md](../operator-delegation.md), log row 2026-11-25 05:25), Claude and Codex agreeing; not Joshua's words. The proposal and its evidence are in
[plan1-decisions-proposed.md](plan1-decisions-proposed.md). In short:
- **Q1, (b).** The registration gate is a mode of the controller, in its own repository. The
  relay on the work repository's `main` dispatches it for every pull request to `main` and every
  push to `main`, and the controller App posts the result on the exact work-repository SHA it
  checked. Every run checks hashes and transitions; only a new registration also runs its
  reproduction. The work repository holds no verifier and no registration workflow.
- **Q2.** The base-revision run uses the same environment definition as candidate runs (plan 2,
  open question 4) and records its identity.
- **Q3.** The approving review of the package pull request is enough.
- **Q4.** One reproduction `test_id` per package. A test with two assertions proves on the base
  only the first one that fails, since the test stops there.

Manual dispatch by Joshua covers demonstrations only; it stands in for neither identity test
run 2 nor plan 9's preflight.

## Spec sections

- The acceptance package (all eight parts and the rules under it)
- Evidence and the receipt: "The first build's trust model", the first two bullets
- The workflow: steps 1 and 2
- Lifecycle: "The requirement changes"
- Before any build, implementation defaults: "Intended reason" and "Overdue"

## Interfaces

**`package.json`** (in `.prefrontal/packages/<id>/`):
- `id`, `requirement` (plain words), `base_revision` (pinned commit)
- `reproduction`: `test_id`, `expected_outcome: "failed"`, `reason_prefix` (a literal string
  the assertion message must start with; it replaced a regex `message_pattern`, which could
  match with zero width, by the 2026-11-21 ruling)
- `regression`: the same `test_id`; it must pass on the candidate
- `existing_tests`: named test ids or paths
- `known_omissions` (a list of strings)
- `scope` (fnmatch globs, as in `check_order.py`)
- `attempt_budget` (default 3)
- `due` (optional ISO date)
- `supersedes` (optional id)

Check files sit beside it in `checks/`. That keeps them out of the target's test discovery: First Passage sets `testpaths = ["tests"]`, and pytest skips dot-directories by default.

**`registry.json`**: one entry per registration, holding `id`, `kind` (`package` or `chain`), `files` (each path with its sha256), `registration_hash`, and `supersedes`. The `registration_hash` is the sha256 of the canonical JSON of the sorted (path, sha256) list, and the receipt names it.

**`reflection/package.py`** (pure):
- `validate_package(dict) -> list[str]`. It rejects a `reason_prefix` that is empty, only
  whitespace, or contains `\n` or `\r` (2026-11-21)
- `validate_chain(chain, packages) -> list[str]`: every milestone's package has a frozen
  reproduction (check file hash, `test_id`, `expected_outcome: "failed"`, `reason_prefix`).
  Added 2026-11-21. Chains only: a single-step package is not gated by it
- `registration_hash(files: dict[path, sha256]) -> str`

**`reflection/registry.py`**:
- `check_hashes(registry, read) -> list[str]`
- `check_transition(base_registry, head_registry) -> list[str]`: a registration on the base may not change or disappear, and a new registration may only supersede an existing one. This mirrors `check_order.check_transition`.

**`reflection/reproduce.py`**:
- `classify(junit_xml, test_id) -> Outcome`, where `Outcome` is one of `failed`, `error`, `skipped`, `not_collected`, `passed`
- `check_intended_reason(outcome, message, expected) -> list[str]`: only `failed` counts,
  and only when the failure message starts with `AssertionError: ` and the first line of the
  rest starts with the literal `reason_prefix`. A failure from any other exception type does
  not count. A setup or import `error` does not. This applies to every reproduction, a
  single-step package's included (2026-11-21). pytest's JUnit XML records an
  `AttributeError` or `RuntimeError` raised in a test body as `<failure>`, the same element as
  an assertion, so `failed` alone cannot tell them apart; the exception class appears only as
  the start of `message`, which is pytest's formatting and not a documented contract. A test
  pins it (below).

**Registration gate**: `python -I -m reflection.registry --gate`. CI runs it on every pull request to main and on every push to main. It checks hashes and transitions, then runs the reproduction on `base_revision` and checks the intended reason.

For a chain (2026-11-21), the gate applies `validate_chain`, then runs the first milestone's
reproduction on the chain's pinned base and checks its intended reason. A chain that fails
either is refused.

**Exception for later milestones (2026-11-21).** The reproductions of milestones after the
first are frozen at registration but not proved there. The controller proves each one on its
predecessor's accepted tree, when that predecessor is accepted (plan 5, step 4). Until then
that milestone's proof is unresolved, and no submission for it is admitted. This is the one
place where a reproduction is proved after registration.

**Writing a falsifier for an additive milestone.** A milestone that introduces a module or
symbol the predecessor tree lacks must not import it at module level: that is a collection
error, which never counts. The check looks it up inside the test body without raising
(`importlib.util.find_spec`, or `getattr(module, name, None)`), treats only the absence of the
named module or one of its parent packages as absence, re-raises any other import failure,
and asserts with a message that starts with the `reason_prefix`. The worked example and the
runs behind it are in the proposal, Part B item 2.

## Files

- `reflection/package.py`, `reflection/registry.py`, `reflection/reproduce.py`
- The registration mode of the controller workflow, in the controller repository (open question 1, decided (b)). No registration workflow is vendored into the target repo
- `tests/test_package.py`, `tests/test_registry.py`, `tests/test_reproduce.py`

## Tests

| Case | Test |
| --- | --- |
| D4 | The reproduction errors on import, or fails without the registered reason prefix, or is skipped or not collected: the gate fails and registration is refused. The same for a chain's first milestone on the chain's pinned base |
| D4 (not an assertion) | A reproduction that fails in the test body with an `AttributeError`, a `RuntimeError` or an in-body `ModuleNotFoundError`, even with text that starts with the prefix: refused. Applies to single-step packages too (2026-11-21) |
| D4 (reason prefix) | A `reason_prefix` that is empty, only whitespace, or contains `\n` or `\r` is rejected by `validate_package`. A failure whose message contains the prefix later in the line, but does not start with it, does not count (2026-11-21) |
| D4 (additive) | A falsifier written by the additive rule, on a tree missing the module or the symbol, fails by assertion with the registered reason and counts. The same check with a top-level import of the missing module is a collection error and does not count (2026-11-21) |
| D4 (additive, missing ancestor) | The looked-up module's parent package is absent: the check fails by assertion with the registered reason, and counts (2026-11-21) |
| D4 (additive, broken parent) | The parent package exists but its import raises `ModuleNotFoundError` for an unrelated dependency: the check fails with that error, not the registered assertion, and does not count (2026-11-21) |
| (unit, format) | In the pinned pytest environment, an assertion with a message is recorded with a JUnit `message` starting `AssertionError: `. If a pytest upgrade changes that, this test fails before any proof is misread (2026-11-21) |
| (unit, gate) | A chain is refused when any milestone's package lacks a frozen reproduction (2026-11-21) |
| D3 (registration half) | Editing a registered package file or entry on a pull request to main fails the gate |
| D9 | A changed requirement is a new registration with `supersedes`. The old entry and files are untouched, and the gate passes |
| (unit) | Hashes use committed blobs, so CRLF in the working tree doesn't change them. Schema rejections, and optional `due` parsing |

## Dependencies

None. This is the first build step. The GitHub half of the gate needs plan 9's branch protection to block merges.

## Open questions

Questions 1 to 4 were decided under the delegation of 2026-11-25 ([operator-delegation.md](../operator-delegation.md), log row 2026-11-25 05:25), Claude and Codex agreeing; not Joshua's words; see the amendment above.

1. **Which code runs the registration gate.** *Decided: (b).* A `pull_request` workflow runs the pull request's own copy of the vendored verifier, which the bot could edit on the preparation branch. Options:
   - (a) Accept it, relying on CODEOWNERS and the operator's approving review of the diff.
   - (b) Make registration a mode of the controller (plan 2): `workflow_dispatch` on main, with the branch guard in the YAML, trusted code pinned at `github.sha`, and the package pull request's head as data. The base-revision run happens in a job with no write permission, as plan 2's `verify` does.
   - (c) Use `pull_request_target`, run main's verifier, and check out the package only as data.

   (b) and (c) keep the guard and the trusted code out of anything the bot can edit, which is the defect Codex's review found in the controller. (a) does not.
2. **Environment for the base run.** *Decided: yes, the controller's environment definition.* Should the reproduction run on `base_revision` use the same locked-dependency environment as the controller (plan 2)? Probably yes, so that "fails for the intended reason" and "passes on the candidate" mean the same environment.
3. **Recording approval.** *Decided: the approving review alone.* Is the approving review of the package pull request (plan 9's CODEOWNERS rule) enough by itself? The other option is for the gate to also record the approver's login in the merge commit.
4. **Packages that need more than one reproduction.** *Decided: one `test_id` per package.* Is one reproduction `test_id` per package enough for the pilot's bug fixes, or do some need a list?
