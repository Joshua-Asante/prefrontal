# Plan 1: Acceptance package and registration

## Goal

Define the acceptance package and register it on the protected branch with hashes, so that it can't change once frozen. Before registration, prove that the reproduction check fails on the base revision for the intended reason.

## Spec sections

- The acceptance package (all eight parts and the rules under it)
- Evidence and the receipt: "The first build's trust model", the first two bullets
- The workflow: steps 1 and 2
- Lifecycle: "The requirement changes"
- Before any build, implementation defaults: "Intended reason" and "Overdue"

## Interfaces

**`package.json`** (in `.prefrontal/packages/<id>/`):
- `id`, `requirement` (plain words), `base_revision` (pinned commit)
- `reproduction`: `test_id`, `expected_outcome: "failed"`, `message_pattern` (a regex)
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
- `validate_package(dict) -> list[str]`
- `registration_hash(files: dict[path, sha256]) -> str`

**`reflection/registry.py`**:
- `check_hashes(registry, read) -> list[str]`
- `check_transition(base_registry, head_registry) -> list[str]`: a registration on the base may not change or disappear, and a new registration may only supersede an existing one. This mirrors `check_order.check_transition`.

**`reflection/reproduce.py`**:
- `classify(junit_xml, test_id) -> Outcome`, where `Outcome` is one of `failed`, `error`, `skipped`, `not_collected`, `passed`
- `check_intended_reason(outcome, message, expected) -> list[str]`: only `failed` with a matching message counts. A setup or import `error` does not.

**Registration gate**: `python -I -m reflection.registry --gate`. CI runs it on every pull request to main and on every push to main. It checks hashes and transitions, then runs the reproduction on `base_revision` and checks the intended reason.

## Files

- `reflection/package.py`, `reflection/registry.py`, `reflection/reproduce.py`
- `reflection/workflows/prefrontal-registration.yml` (a template, vendored into the target repo)
- `tests/test_package.py`, `tests/test_registry.py`, `tests/test_reproduce.py`

## Tests

| Case | Test |
| --- | --- |
| D4 | The reproduction errors on import, or fails with a non-matching message, or is skipped or not collected: the gate fails and registration is refused |
| D3 (registration half) | Editing a registered package file or entry on a pull request to main fails the gate |
| D9 | A changed requirement is a new registration with `supersedes`. The old entry and files are untouched, and the gate passes |
| (unit) | Hashes use committed blobs, so CRLF in the working tree doesn't change them. Schema rejections, and optional `due` parsing |

## Dependencies

None. This is the first build step. The GitHub half of the gate needs plan 9's branch protection to block merges.

## Open questions

1. **Which code runs the registration gate.** A `pull_request` workflow runs the pull request's own copy of the vendored verifier, which the bot could edit on the preparation branch. Options:
   - (a) Accept it, relying on CODEOWNERS and the operator's approving review of the diff.
   - (b) Make registration a mode of the controller (plan 2): `workflow_dispatch` on main, with the branch guard in the YAML, trusted code pinned at `github.sha`, and the package pull request's head as data. The base-revision run happens in a job with no write permission, as plan 2's `verify` does.
   - (c) Use `pull_request_target`, run main's verifier, and check out the package only as data.

   (b) and (c) keep the guard and the trusted code out of anything the bot can edit, which is the defect Codex's review found in the controller. (a) does not.
2. **Environment for the base run.** Should the reproduction run on `base_revision` use the same locked-dependency environment as the controller (plan 2)? Probably yes, so that "fails for the intended reason" and "passes on the candidate" mean the same environment.
3. **Recording approval.** Is the approving review of the package pull request (plan 9's CODEOWNERS rule) enough by itself? The other option is for the gate to also record the approver's login in the merge commit.
4. **Packages that need more than one reproduction.** Is one reproduction `test_id` per package enough for the pilot's bug fixes, or do some need a list?
