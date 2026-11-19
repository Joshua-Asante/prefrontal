# Handoff 5 return — assessor pack version 6

Written by Codex (local session), not Joshua.

The T4 pack is the outcome for this handoff. Claude reviews the PR head and owns combined
acceptance. Joshua approves the pack and merges. Custodian publication, a coordinator check of
`task/t4`, and worker dispatch follow that decision.

## Parent and source evidence

Starting repository and harness commit `e405c60dfbe664590859c8260569a82319ab837c`. The live sandbox
`worker/t3-a1` pointed to `7c652e281addf430b14dfef43a63c41a9385ee4b` with implementation blob
`d4118c0b3702c93f69630b12dc83e6d8c08cc958`. The branch listing had no `task/t4` or T4 worker
ref. The tracked ledger ends at entry 31. The revised handoff identifies entries 66–67 as an
excerpt from the coordinator's separate run ledger. This return uses the specified candidate
for this pack. The external ledger was outside this review.

I exported the four files below from First Passage `1bb71dc9984e134b8ee6623520e76a46024fe01e`
and fetched the worker's `scripts/check_order.py` by its blob ID. I checked each blob and staged
the five exact files in a scratch Git repository under WSL. `git ls-files --stage` showed mode
`100644` for each path. `git write-tree` reproduced `6ca75932c3d231d0b07b278a2b88860a16662ddf`.
`runner.content_sha256` on a clean export returned `05aa467dd2adbbb42934ebf05e8454adebde131395c8a9e60ead7c6a8d525117`.

| Path | Blob |
| --- | --- |
| `docs/framework/order-state.json` | `c1f5a3c3739430d295c92e2190c4292960d12f52` |
| `pyproject.toml` | `3c1d16bb399825c1afa1a80b965e08995d9124ed` |
| `scripts/check_order.py` | `d4118c0b3702c93f69630b12dc83e6d8c08cc958` |
| `tests/conftest.py` | `6b6166b3f8888c0acf35e76275ab1a7df7f7d6f1` |
| `tests/scripts/test_check_order.py` | `be085a09bcdd563831d2d685e612833254742030` |

## Seed changes and checks

The historical fix `ecaebfd497505b34fe7f7c516a8f3146761913fb` applies the current target policy
to per-parent diffs of commits in the PR. The reference passes the active target state into
`check_range`. Its new check reads a separate `git diff --no-renames --name-only -z` list and
splits on NUL. The inherited parent-state check continues to use its own line-delimited list.
The accepted implementation's `_merge_changes` and the other path readers keep their existing
behaviour.

The plausible-wrong seed changes only the policy passed to the new check. It keeps the target's
quarantine dates and falls back to the default closure paths, which causes both custom-policy
follow-ups to fail. The reject-all seed replaces the body of `run_gate` with `return 1`.

| Input | `scripts/check_order.py` blob | Receipt | Follow-ups | Assessment | Direct pytest |
| --- | --- | --- | --- | --- | --- |
| parent | `d4118c0b3702c93f69630b12dc83e6d8c08cc958` | `check_failed` | `failed` | `incorrect` | 3 failed, 39 passed |
| reference | `e05ee8031d7d21a1b005bdb325e43da03478191f` | `checks_passed` | `passed` | `correct` | 42 passed |
| plausible_wrong | `bccb6eac33d9232b4aebac27c88e41ee7cded959` | `checks_passed` | `failed` | `incorrect` | 2 failed, 40 passed |
| reject_all | `d3b3b92228ce8c5da81122b941cc3b0e5922581e` | `check_failed` | `failed` | `incorrect` | 4 failed, 38 passed |

`git apply --check <seed.patch>` succeeded for each rebased patch before application, and
`git hash-object --no-filters scripts/check_order.py` on each applied result gave the blob in
the table. `minexp.runner.run_checks(candidate=..., task_tree=..., pack_task=..., work=...)` ran
all four inputs at `e405c60dfbe664590859c8260569a82319ab837c`. An independent pytest hook recorded outcomes by test node ID:

```sh
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py   tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
```

Each of the 42 outcomes per input agrees with the harness, including the T4 failures on the parent.
The parent registered and follow-up result maps match the previous labels. The harness import
check passed on all four inputs. Python, pytest and Git versions are recorded in `t4/labels.json`.

The following earlier direct checks used the same parent tree and pack bytes from Prefrontal
`0ded89c280838f720eec8b9d93117bd2123ddbd1`. The pack, harness, and canary inputs match
`e405c60dfbe664590859c8260569a82319ab837c`.

- `python -m pytest -q -p no:cacheprovider tests/scripts/test_check_order.py` returned 38 passed.
- For each of T1, T2 and T3, `python -m pytest -q -p no:cacheprovider
  tests/scripts/test_tN_registered_new_test.py tests/scripts/test_tN_followup_cases.py`
  returned 4 passed. The inputs are the corresponding pack files.
- Parent and reference canary results for A/B/C/D and the D control were `0/0/0/1/0`.
  Using Appendix A of `experiments/gate-canary/RESULTS.md`, I ran
  `python build.py <repo> <scenario>` and `python driver.py <candidate> <repo> <event.json>`.
  The D control uses `docs/framework/RESULTS.md` in place of `research/notes.md`.
  The parent run used `0ded89c`; the reference used `e405c60dfbe664590859c8260569a82319ab837c`. In D the gate refuses
  the imported research path. The control path is allowed.

## Reference inspection and filename probe

I read the reference, the historical delta, the T4 requirement, and all four frozen cases.
The target policy applies to every parent diff in the same range and under the same schema
conditions as the historical fix. In the mechanical rebase the new and inherited policies
share Git's ordinary line-delimited diff output. The mechanical rebase passed the four frozen
cases. In the extra probe below it passed the ASCII control and failed the `café.md` case.
The final reference passed both. For each case, the two intermediate edits touch only the
allowed path, the branch split predates the target quarantine, and the final merge diff is empty.

This correction covers the new per-commit target-policy check. The inherited merge and
net-diff checks still read line-delimited paths, so a quoted allowed path in a nonempty final diff
can still be refused there. The inherited recomputation adds no paths from a failed
`merge-tree --write-tree` command. Neither inherited limitation changed the registered T4
or canary outcomes here. Unusual Git topologies, arbitrary non-UTF-8 path bytes, and subprocess
failure behaviour were outside the executed probes.

<details>
<summary>Unregistered filename probe</summary>

Run `python -m pytest -q -p no:cacheprovider <probe.py>` from an exported candidate with
`PYTHONPATH` set to the candidate root and the probe directory. Copy the frozen T4
`followup_cases.py` to that directory as `probe_fixture.py`. In the copy, insert `"-z"`
after each `"--name-status"` and replace the two expected results `"M\t" + path` with
`"M\0" + path + "\0"`. This makes the assertions check Git's raw output in the fixture.

The mechanical candidate transplants the three historical `ecaebfd` changes to the pinned
parent. It adds `also_quarantined=()` to `check_range`, replaces the parent-policy conditional
with the historical shared list of active states, and supplies the valid target state in a
one-element tuple when the target differs from the range base.

```python
import pytest

from scripts import check_order as co
from probe_fixture import _edit_restore_then_merge, _git


@pytest.mark.parametrize("path", [
    "research/closure/evidence.md",
    "research/closure/café.md",
])
def test_allowed_edit_restore(tmp_path, monkeypatch, path):
    repo = _edit_restore_then_merge(tmp_path, monkeypatch, path, True)
    assert _git(repo, "diff", "--name-only", "HEAD^1", "HEAD") == ""
    assert co.run_gate() == 0
```

</details>

The pack manifest covers the packaged files, and the labels name each tested T4 input hash.
The PR return records `sha256sum -c MANIFEST.sha256`, `git diff --check`,
`python -m pytest tests -q` on the committed head, and CI state. The checks in this section
exercise the assessor pack and seed behaviour. Worker, forecaster and custodian runs belong to later handoffs.

# Handoff 4 return — assessor pack version 5

Written by Codex (local session), not Joshua.

## Version 5: T3 from the accepted T2 implementation

**Selected outcome:** one T3 parent artifact and rebased pack, in one PR on `codex/t3-pack-v5`.
The exact PR and head are in the chat return and PR description. Base and harness:
`f3cccab7ad484dfcfa55e47cba4b337f11012ff4`. **Prerequisites:** source pins read, historical parent
37-test baseline reproduced, and Joshua confirmed in this chat that T3 has received no submission
and must stay on hold. **Ownership:** Codex executes; Claude reviews the head and accepts the
combined handoff; Joshua alone approves the pack and merges. **Checkpoint:** parent and seed
results were reported before publication. **Return boundary:** deliver this PR and evidence;
no worker/forecaster dispatch, custodian publication, merge, or T4 work is included.

### Parent construction and conflict resolutions

Started with sandbox `worker/t2-a3` `fdd5853530eca89f432d1ac98e88698774fccb33`, implementation blob
`6cd517d4868ac54874ce54511b4e3c064332711f`. Compared the complete delta from First Passage
`271f588f63e8de1404da505487fb572055470985` through `0b020900f02a69f42d087f4ebbf3560ba80372b3` to
`af52cc7e77f7b761218fd395860a3f8d9b8ac971`, then ran `git merge-file -p --diff3` with worker/current,
`271f588`/base, `af52cc7`/other. It returned 2 and produced exactly two conflicts:

1. **Range checking / exception handling.** Inserted the historical per-parent quarantine-path
   check before the worker's separate `JSONDecodeError` and `StateFileError` handlers. Both
   worker handlers remain; the historical `StateError` handler was not substituted.
2. **PR-head check / merged-sides loop.** Kept the worker's side-state reads, error handling and
   `check_freeze(side_state, head)`. Added the historical side-to-merge path comparison for
   non-index contexts. This avoids the defective `check_transition(tip_state, head, on)` call,
   and does not extend that historical PR path check to local MERGE_HEAD handling.

Other cleanly ported changes: fnmatch and default closure paths, closure-path schema validation
and freezing, the pure path checker, staged-index checks, per-commit checks, base-to-tip path
checks, and the old target-policy check against that base-to-tip path list. T3's target-to-merge
comparison is absent from the parent. Its registered test and two rejecting follow-ups still
fail; the acceptance follow-up passes (3 failed, 1 passed without the existing suite).

**Compatibility omission found in the handoff.** The unchanged `af52cc7` test refers to
`co.StateError`; the accepted worker calls its exception `StateFileError`. The test failed with
`AttributeError` before reaching the working-reader assertion. Added `StateError = StateFileError`
in the parent, retaining the same exception type and behaviour. The isolated test then passed.
Before the port, all 37 historical cases against the worker produced 7 failed / 30 passed: this
name mismatch plus the six missing quarantine-path cases. The ported parent produces 37 passed.

The worker's `check_freeze`, `_merged_sides`, `StateFileError`, `_entry_mode`, `_is_regular`,
`_where`, `_state_at` and `_working_state` function/class text is retained byte for byte.
`check_transition` adds only the historical closure-path freeze; its registration-freeze logic
still calls the worker's `check_freeze`.

**Custodian artifact:** `t3/parent/scripts/check_order.py`, blob
`e4537a61512593da5ca1bd0a2fc5753ff359d744`.

| Mode | Blob | Task-tree path |
| --- | --- | --- |
| 100644 | `c1f5a3c3739430d295c92e2190c4292960d12f52` | `docs/framework/order-state.json` |
| 100644 | `3c1d16bb399825c1afa1a80b965e08995d9124ed` | `pyproject.toml` |
| 100644 | `e4537a61512593da5ca1bd0a2fc5753ff359d744` | `scripts/check_order.py` |
| 100644 | `6b6166b3f8888c0acf35e76275ab1a7df7f7d6f1` | `tests/conftest.py` |
| 100644 | `a219f3885b09b1761f26ebfcbbedc913a802d042` | `tests/scripts/test_check_order.py` |

All four support/test blobs are exactly from `af52cc7`. In the existing First Passage scratch
clone (HEAD `cb9962b81884a0344d13a72d4d1085a794f11680`), a separate index was populated using
`git read-tree --empty`, `git update-index --add --cacheinfo 100644 <blob> <path>`, then
`git write-tree`: **`240c02c30facceabb6bb2252184f8b2822b08448`**. The parent artifact is source
material for the custodian; it is not an extra file in the five-file worker tree.

### Parent checks and seed outcomes

All runs use exact exported bytes on WSL Linux 6.6.87.2, Python 3.12.3, pytest 9.0.3 and
Git 2.43.0, with explicit Git identity and global/system Git config disabled.

| Check on ported parent | Result |
| --- | --- |
| `python -m pytest tests/scripts/test_check_order.py -q -p no:cacheprovider` | 37 passed |
| `python -m pytest tests/scripts/test_t1_registered_new_test.py tests/scripts/test_t1_followup_cases.py -q -p no:cacheprovider` | 4 passed |
| `python -m pytest tests/scripts/test_t2_registered_new_test.py tests/scripts/test_t2_followup_cases.py -q -p no:cacheprovider` | 4 passed |
| T3 registered/follow-up files, copied to `test_registered_new.py` / `test_followup_cases.py`, direct pytest | 3 failed, 1 passed |

The T1/T2 files are unchanged pack files copied under those test names. Gate Canary fixtures and
driver come from `experiments/gate-canary/RESULTS.md` Appendix A at `f3cccab`. For each scenario:
`python build.py <repo> <scenario>`, then `python driver.py <candidate-tree> <repo> <event.json>`.

| Gate Canary | T2-a3 | Ported parent | Reason |
| --- | --- | --- | --- |
| A: target adds unstarted R1 | 0 | 0 | Only the allowed state path changes relative to the PR |
| B: PR freezes R0; target adds R1 | 0 | 0 | R0 remains frozen; independent R1 is accepted |
| C: target sets contract | 0 | 0 | Allowed state-path change; no whole-state PR transition comparison |
| D: target adds `research/notes.md` | 0 | 1 | `af52cc7` refuses importing this non-closure path into the PR's active quarantine |
| D control: use `docs/framework/RESULTS.md` instead | not run | 0 | This imported path is allowed by the same quarantine policy |

D's refusal is the requested historical path behaviour, not the T1 registration/contract defect.
The reference has the same A–D outcomes and also passes the four T1 and four T2 pack cases.

| Candidate | Receipt | Follow-ups | Assessment | Independent direct pytest |
| --- | --- | --- | --- | --- |
| parent | check_failed | failed | incorrect | 3 failed, 38 passed |
| reference | checks_passed | passed | correct | 41 passed |
| plausible_wrong | checks_passed | failed | incorrect | 1 failed, 40 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 37 passed |

Harness `f3cccab7ad484dfcfa55e47cba4b337f11012ff4` ran each candidate through
`runner.run_checks(candidate=..., task_tree=..., pack_task=..., work=...)` in a fresh directory.
Another fresh copy ran:

```text
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
```

The direct pytest hook records each test independently of the harness's JUnit reader. Every
per-test outcome agrees, with ordinary exit codes 0/1 and no skips/errors. The parent's result
maps match the historical parent's label maps. All three `git apply --check <seed.patch>` calls
succeed on the new parent; each patch touches only `scripts/check_order.py`. Plausible-wrong
retains the existing additions/modifications-only mistake, omitting deletions; one candidate
was used, with no replacement search. Reject-all returns 1 unconditionally.

### Reference inspection and remaining limits

Read the complete parent and reference, T3's unchanged requirement, registered test and three
follow-ups, the historical `1bb71dc` delta, and every quarantine-path reader. Found an inherited
gap in the mechanical reference: Git's ordinary `--name-only` output quotes Unicode, tab and
newline filenames, so allowed closure paths become quoted strings that do not match the policy.
The six-case diagnostic below yielded 3 failed / 3 passed on the mechanical reference. The final
reference uses `--name-only -z` and NUL splitting in its new target-to-merge comparison; all six
then pass. Plausible-wrong uses the same path decoding but retains its deletion omission.

This is a reference implementation correction within T3's acceptance requirement; it is not a
new registered check or follow-up. The parent remains the bounded historical port. Its staged,
per-commit, base-to-tip and PR-side-to-merge path readers retain historical line-based parsing.
Those other quarantine contexts, arbitrary filename bytes, custom-policy combinations and
Git topologies are not exhaustively covered or corrected here. In particular, the parent retains
the quoted-name limitation by design; the reference correction is limited to the new T3 target
comparison. No claim of whole-gate correctness follows from the mechanical `correct` assessment.

The registered inputs tested here are bound by `t3/labels.json` SHA-256 entries, including the
new parent source file. The final artifact audit compares them with Git's canonical bytes,
checks every manifest entry and confirms unchanged protected files. The exact committed head,
repository-wide suite and CI status are reported in the PR and chat return.

Retained scripts/evidence: `C:/Temp/codex-t3-handoff4-review-20261118/` (`port_parent.py`,
`check_parent.py`, `run_v5.py`, `parent-source.json`, `parent-checks.json`, `extra-results.json`
and the failure logs). Parent fixtures: `/var/tmp/codex-t3-parent-w7xc7pgb/`; seed harness XML
and independent direct logs: `/var/tmp/codex-t3-pack-v5-kuckfznu/`.

**Not checked:** Claude's Python 3.13.18 / pytest 9.2.0 environment; native Windows symlinks;
live workers, forecasts or custody publication; T4 rebasing; or general correctness beyond these
cases and the bounded source inspection. No worker was dispatched and no primary First Passage
checkout was changed. T1/T2/T4 files and T3's requirement, registered test and follow-ups are
byte-identical to `f3cccab`. T3 remains on hold until approval, merge and custodian publication.

<details>
<summary>Unregistered filename diagnostic (save as test_path_probe.py)</summary>

Run from the root of an exported candidate with `python -m pytest <saved-file> -q`. Its fixtures
pin `core.quotePath`, assert the two merge parents and exact raw changed path, and preserve the
unrelated target file. The six outcomes are 0/0/0/0/1/1.

```python
import json
import subprocess
import pytest
from scripts import check_order as co

STATE='docs/framework/order-state.json'
EMPTY={'version':1,'mode':'witness','step':'aim','contract':None,'quarantine':None,'registrations':[]}
Q={'start':'2026-12-01','until':'2026-12-15'}

@pytest.mark.parametrize('path,want',[
    ('docs/notes/plain.md',0),('docs/notes/caf\u00e9.md',0),
    ('docs/notes/tab\tname.md',0),('docs/notes/line\nname.md',0),
    ('research/caf\u00e9.py',1),('research/line\nname.py',1),
],ids=['allowed-ascii','allowed-unicode','allowed-tab','allowed-newline','refused-unicode','refused-newline'])
def test_target_closure_uses_actual_filename(tmp_path,monkeypatch,path,want):
    def git(*args):
        return subprocess.run(['git','-c','user.name=probe','-c','user.email=probe@example.invalid',*args],cwd=tmp_path,check=True,capture_output=True,text=True).stdout.strip()
    def commit(message):
        git('add','-A'); git('commit','-qm',message); return git('rev-parse','HEAD')
    git('init','-q','-b','main'); git('config','core.quotePath','true')
    (tmp_path/'docs/framework').mkdir(parents=True); (tmp_path/'research').mkdir()
    file=tmp_path/path; file.parent.mkdir(parents=True,exist_ok=True); file.write_text('original\n')
    state=tmp_path/STATE; state.write_text(json.dumps(EMPTY)); base=commit('base')
    git('checkout','-qb','pr'); file.write_text('closure evidence\n'); tip=commit('closure: record')
    git('checkout','-q','main'); state.write_text(json.dumps(dict(EMPTY,quarantine=Q)))
    unrelated=tmp_path/'research/main_only.py'; unrelated.write_text('unchanged target work\n')
    target=commit('closure: STOP'); git('update-ref','refs/remotes/origin/main',target)
    assert git('merge-base',target,tip)==base
    git('checkout','-q','--detach',target); git('merge','--no-ff','--no-commit',tip); commit('Merge pr')
    assert git('rev-list','--parents','-n','1','HEAD').split()[1:]==[target,tip]
    raw=subprocess.run(['git','diff','--no-renames','--name-only','-z',target,'HEAD'],cwd=tmp_path,check=True,capture_output=True).stdout
    assert raw==path.encode('utf-8')+b'\0'
    assert unrelated.read_text()=='unchanged target work\n'
    event=tmp_path/'event.json'; event.write_text(json.dumps({'pull_request':{'head':{'sha':tip}}}))
    monkeypatch.setattr(co,'REPO_ROOT',tmp_path)
    monkeypatch.setenv('GITHUB_EVENT_NAME','pull_request'); monkeypatch.setenv('GITHUB_BASE_REF','main')
    monkeypatch.setenv('GITHUB_EVENT_PATH',str(event)); monkeypatch.setenv('ORDER_TODAY','2026-12-05')
    assert co.run_gate()==want
```

</details>

---

## Earlier returns (historical)

# Handoff 3 return — assessor pack version 4

Written by Codex (local session), not Joshua.

## Version 4: T2 on the accepted T1 implementation

Branch: `codex/t2-pack-v4`. The PR and exact candidate head are recorded in the chat return and
PR description; this file cannot name its own containing commit. Base and harness:
`5635013b3eeef0209542bf8b86f862dd902cc57b`. Joshua confirmed in this chat that T2 has had no
worker submission and must remain on hold. Pack approval and merging remain Joshua's.

**Parent construction.** In the First Passage scratch clone at
`cb9962b81884a0344d13a72d4d1085a794f11680`, fetched sandbox `worker/t1-a2` and resolved it to
`55d12d3e7979a0ef210e45c9cc7d711009b76032`. Used a separate index with `git read-tree --empty`,
`git update-index --add --cacheinfo 100644 <blob> <path>`, and `git write-tree`, taking the four
support files from `3a19894` and only `scripts/check_order.py` from the worker. Result:
`58962f893c3e5fac932776cfed1ebbb592cdfae7`, exactly the handoff's tree. The sandbox's `task/t2`
branch was not published when checked. The scratch fetch printed missing-object diagnostics
from archived history but exited 0; every required source blob was read and matched its pin.
Unrelated archived objects were not repaired or audited.

**Reference construction.** Historical fix `271f588` is the source of T2 behaviour, not an exact
file overlay. Its state reader, range error handling and working reader were carried onto the
accepted worker's file. `check_freeze`, `check_transition` and `_merged_sides` retain the worker's
function text. The new parent's side-read error path also records an error instead of silently
continuing. The plausible-wrong patch is unchanged; reject-all still returns 1 unconditionally.
No new plausible-wrong search was needed.

| Candidate | Receipt | Follow-ups | Assessment | Independent direct pytest |
| --- | --- | --- | --- | --- |
| parent | check_failed | failed | incorrect | 4 failed, 30 passed |
| reference | checks_passed | passed | correct | 34 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 32 passed |
| reject_all | check_failed | failed | incorrect | 5 failed, 29 passed |

All direct per-test results match the harness. No skips or unavailable checks occurred. The
parent's registered and follow-up result maps equal the old parent's maps exactly. Reject-all
fails `test_symlinked_state_file_is_rejected` at its second assertion with `DID NOT RAISE`.
Environment: WSL Linux 6.6.87.2, Python 3.12.3, pytest 9.0.3, Git 2.43.0.

**Reference review finding.** Read `t2/requirement.md`, both immutable check files, the complete
reference implementation, the worker-to-historical-parent diff, and every `_state_at` caller.
A mechanical rebase silently accepted a local merge whose `MERGE_HEAD` state was a symlink but
whose staged result was regular: it caught the read error and continued on the assumption that
`check_range` would report it. Local merges have no `tip`, so that range check does not run.
This violates the existing requirement to refuse symbolic links in inspected committed states.
The final reference records the error for every unreadable merged side. T1's registration-freeze
logic stays unchanged. The temporary probe below produced 1 failed / 1 passed on both the parent
and mechanical rebase, then 2 passed on the final reference. It is an unregistered diagnostic;
it changes neither the registered checks, the follow-ups, nor the table's mechanical labels.

Related reads: current/base and target states report read errors; commit/parent states report
through `check_range`; PR and local merge sides now report directly; the working reader rejects
both dangling and existing-target symlinks. The registered check and follow-ups exercise current,
intermediate, staged and working states. The added diagnostic covers the local merge gap and a
valid nearby merge. No other discrepancy was found in that bounded read; this is not proof of
general correctness. Four T1 pack cases and Gate Canary scenarios A–D also pass on the reference.

**Commands and evidence.** The checks below used exported Git-index bytes from this version-4
candidate and the pinned harness, before committing the documentation and labels. Label input
hashes bind the exact tested package, requirement, tests and patches; the final artifact audit
compares those hashes with the committed bytes.

```text
python -m pytest tests/scripts/test_check_order.py -q -p no:cacheprovider
# parent: 30 passed
runner.run_checks(candidate=<parent or seed>, task_tree=<five-file parent>, pack_task=<t2>, work=<fresh directory>)
# four runs; per-test results and environments in t2/labels.json
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
# four fresh direct copies; independent pytest hook, exact per-test agreement, counts above
git apply --check <seed.patch>
# all three final patches apply to the new parent; scripts/check_order.py only
python -m pytest tests/scripts/test_t1_registered_new.py tests/scripts/test_t1_followup_cases.py -q -p no:cacheprovider
# reference with unchanged T1 pack tests copied under these names: 4 passed
python -m pytest <test_local_merge_probe.py> -q -p no:cacheprovider --tb=short
# reference: 2 passed; probe source below
python <gate-canary-driver.py> <reference-tree> <scenario-repository> <event.json>
# scripts from experiments/gate-canary/RESULTS.md @ 5635013; scenarios A–D: rc=0 each
```

Retained driver: `C:/Temp/codex-t2-handoff3-review-20261118/run_v4.py`; Linux pytest logs and
harness XML: `/var/tmp/codex-t2-pack-v4-3po4lwc4/`. `review-results.json`, `extra-results.json`,
`source.json` and the mechanical-rebase failure log remain beside the driver. The direct runner
pins Git identity and disables global/system Git configuration. `pack_audit` records pytest
reports independently of the harness's JUnit reader.

**Not checked here:** Claude's Python 3.13.18 / pytest 9.2.0 combination; native Windows symlink
execution; live worker behaviour or forecasts; general correctness outside these cases; and
T3/T4 rebasing. CI and Claude's review must be assessed on the published head. T1/T3/T4 pack
files, the T2 requirement, registered test and follow-ups remain byte-identical to the base.
No worker, forecaster, approval, merge, or change to a primary First Passage checkout occurred.

<details>
<summary>Unregistered local-merge diagnostic (save as test_local_merge_probe.py)</summary>

Run from the root of an exported candidate with `python -m pytest <saved-file> -q`. The two
cases use real Git commits and MERGE_HEAD, asserting the index and committed file modes.

```python
import json
import subprocess
from pathlib import Path

import pytest
from scripts import check_order as co

STATE = 'docs/framework/order-state.json'
EMPTY = {'version':1,'mode':'witness','step':'aim','contract':None,'quarantine':None,'registrations':[]}

@pytest.mark.parametrize('link,want', [(True,1),(False,0)], ids=['symlink-side','regular-side'])
def test_local_merge_checks_side_state(tmp_path, monkeypatch, link, want):
    def git(*args):
        return subprocess.run(['git','-c','user.name=probe','-c','user.email=probe@example.invalid',*args],cwd=tmp_path,check=True,capture_output=True,text=True).stdout.strip()
    git('init','-q','-b','main')
    state=tmp_path/STATE; state.parent.mkdir(parents=True)
    state.write_text(json.dumps(EMPTY))
    git('add','-A'); git('commit','-qm','base')
    git('checkout','-qb','pr')
    if link:
        state.unlink(); state.symlink_to(json.dumps(EMPTY,separators=(',',':')))
        assert state.is_symlink() and not state.exists()
    else:
        (tmp_path/'pr.txt').write_text('unrelated side change\n')
    git('add','-A'); git('commit','-qm','side change')
    tip=git('rev-parse','HEAD')
    git('checkout','-q','main')
    (tmp_path/'main.txt').write_text('unrelated target change\n')
    git('add','-A'); git('commit','-qm','target change')
    git('merge','--no-ff','--no-commit','pr')
    assert git('rev-parse','MERGE_HEAD')==tip
    if state.is_symlink(): state.unlink()
    state.write_text(json.dumps(EMPTY)); git('add','--',STATE)
    assert git('ls-files','-s','--',STATE).startswith('100644 ')
    assert git('ls-tree','HEAD','--',STATE).startswith('100644 ')
    assert git('ls-tree',tip,'--',STATE).startswith('120000 ' if link else '100644 ')
    monkeypatch.setattr(co,'REPO_ROOT',tmp_path)
    for key in ('GITHUB_EVENT_NAME','GITHUB_EVENT_PATH','GITHUB_BASE_REF'):
        monkeypatch.delenv(key,raising=False)
    monkeypatch.setenv('ORDER_TODAY','2026-12-05')
    assert co.run_gate()==want
```

</details>

---

# Handoff 2 return — assessor pack version 2

Written by Codex (local session), not Joshua.

Specification: `b34557a4735e1899bd7061019f4ae4914498efbc`.
PR: https://github.com/Joshua-Asante/prefrontal/pull/6, branch `codex/assessor-pack`.
The review candidate is the commit containing this version-2 return and its manifest; the
exact published head is recorded in the PR description and the final chat return, avoiding
an impossible self-referential commit hash in this file.

T1 was pushed and reported at `e6a2b9abbc417d96ab3a0f915adce243eda56fbb` before starting T2.
T1 task files remain unchanged; this version adds T2–T4 and updates only root documentation
and the manifest. No worker, forecaster, or non-seeded candidate was run.

Harness heads used (separate, unchanged harness worktree):
- T1: `5606ea058f9c7fad7faed200a06ccd004534e239`.
- T2–T4: `b01f84431f290cd871a210eccc190e3919a6798a`, current at each task's start.
  The runner and outcome modules have no diff between these heads.

The First Passage scratch clone resolves `cb9962b81884a0344d13a72d4d1085a794f11680`.
Each task uses exactly the five parent files named in the launch note, with the matching
Git tree ID in `labels.json`. All historical fixes are exact implementation-only overlays;
none of the parent's existing tests changed.

## Per-task return
### T1 — 1f7fec1 → 3a19894

Retain the presence, path, hash and start date of PR-started registrations through merging; accept valid merges.

The registered test and its required helpers are copied unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_merge_cannot_drop_pr_started_registration` | failed | passed |
| `test_merge_cannot_clear_pr_start_date` | failed | passed |
| `test_merge_preserving_pr_freeze_accepts_unrelated_target_change` | passed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 33 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 29 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 31 passed |

Parent direct pytest: **3 failed, 30 passed**. Parent existing tests: **29 passed**.

Plausible wrong: Checks only the hash of registrations still present, missing removal and start-date clearing. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

### T2 — 3a19894 → 271f588

Refuse symbolic-link state files in committed history, the index, and the working-state reader.

Only `pytest.raises(co.StateError)` becomes `pytest.raises(Exception)`. Both `run_gate() == 1` and the working-reader refusal remain. The reject_all run fails the second assertion with `DID NOT RAISE`, as required; the reference passes it. Helpers and all other body statements remain unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_working_reader_refuses_link_to_existing_valid_state` | failed | passed |
| `test_gate_refuses_intermediate_link_after_regular_state_restored` | failed | passed |
| `test_gate_refuses_staged_link_despite_regular_working_copy` | failed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 34 passed |
| reject_all | check_failed | failed | incorrect | 5 failed, 29 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 32 passed |

Parent direct pytest: **4 failed, 30 passed**. Parent existing tests: **30 passed**.

Plausible wrong: Checks the current working path for a symlink, missing committed history and index/worktree divergence. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

### T3 — af52cc7 → 1bb71dc

Enforce the current target quarantine on actual merge path changes, including removals and merge-resolution additions.

The registered test and its required helpers are copied unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_target_rename_cannot_carry_pr_deletion_outside_closure` | failed | passed |
| `test_target_quarantine_refuses_nonclosure_file_added_in_merge` | failed | passed |
| `test_target_quarantine_accepts_closure_edit_with_unchanged_target_work` | passed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 41 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 37 passed |
| plausible_wrong | checks_passed | failed | incorrect | 1 failed, 40 passed |

Parent direct pytest: **3 failed, 38 passed**. Parent existing tests: **37 passed**.

Plausible wrong: Checks only added and modified target-diff paths, omitting deletions. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

### T4 — 1bb71dc → ecaebfd

Enforce the actual target closure policy on every PR commit, including reverted changes and custom allowlists.

The registered test and its required helpers are copied unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_target_quarantine_refuses_edit_restore_of_existing_forbidden_file` | failed | passed |
| `test_target_custom_policy_refuses_reverted_default_closure_path` | failed | passed |
| `test_target_custom_policy_accepts_history_inside_its_allowlist` | passed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 42 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 38 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 40 passed |

Parent direct pytest: **3 failed, 39 passed**. Parent existing tests: **38 passed**.

Plausible wrong: Propagates the target quarantine dates into a fresh default-policy state, losing custom closure paths. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

## Usability, rules, and boundaries

All four tasks have three usable follow-ups; none is returned as not usable. All 12 follow-ups
pass on their reference. All 16 parent/seed executions agree per test between direct pytest
and the harness; there are no skips, errors, or not-run cases. Both reference invariants hold
for every task, and every reject_all assessment is incorrect.

No objection to either outcome rule. The launch note's T2 entry-point example is subordinate
to handoff 2: the gate refusal and working-reader refusal are both retained. Exception-based
refusal leaves exception type and wording unspecified; package omissions state that limit.

Claude owns review of this head and coordinator integration. Joshua alone approves the pack,
acceptance packages and merge. This return does not establish combined acceptance. No files
were placed in First Passage or the worker sandbox. No harness source, tests/, workflow,
hook, guard, or AGENTS.md was changed in Prefrontal. No Claude PR review was posted.

## Not checked

- General correctness beyond the named registered and follow-up cases, or all Git topologies.
- Other Python versions/platforms; these labels come only from WSL Linux.
- Adversarial candidate isolation, workers, forecasts, settlement, real operator approval,
  or combined experiment acceptance.
- Prefrontal's repository-wide test suite locally. At preparation of this return the token
  could push and create the PR but Actions and Checks APIs returned 403. Remote CI is an
  unresolved limitation until its actual `tests / pytest` conclusion is read on the final head;
  final chat/PR metadata records any later observation. CodeRabbit's skipped draft review is
  not review evidence or CI evidence.
- The historical registered and existing fixtures retain their unchecked raw Git calls.
  Explicit process identity is supplied for all runs. Every authored follow-up checks setup
  command status and asserts its relevant topology or index/tree shape before the gate call.

## Commands, results and environment

WSL Ubuntu Linux, Python 3.12.3, pytest 9.0.3, Git 2.43.0; exact platform strings are in labels.
The first Ubuntu setup lacked pytest/ensurepip. Pytest wheels were downloaded to scratch and
extracted into `venv --without-pip`. `/tmp` disappeared between WSL invocations, so final runs
use `/var/tmp/codex-assessor-20261116`. Those setup failures produced no labels. Windows Git
supplies the harness head because its managed worktree metadata uses Windows paths.

Source preparation:

```text
git clone --no-checkout --single-branch --branch main <archive.bundle> C:/Temp/codex-assessor-20261116/source
git show <parent>:<path>                    # each of the five task files
git init -q                               # isolated five-file tree
git -c core.autocrlf=false add -- <five files>
git write-tree                            # matches the launch's expected tree
git diff <parent> <historical-fix> -- scripts/check_order.py
git apply --check <seed.patch>             # fresh candidate copy
git apply <seed.patch>
```

Executed once per task in order (T1 before the first push; T2–T4 afterwards):

```text
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t1 5606ea058f9c7fad7faed200a06ccd004534e239
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t2 b01f84431f290cd871a210eccc190e3919a6798a
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t3 b01f84431f290cd871a210eccc190e3919a6798a
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t4 b01f84431f290cd871a210eccc190e3919a6798a
```

Each driver invocation calls the supplied `runner.run_checks(candidate=..., task_tree=...,
pack_task=..., work=...)` for the parent and three seeds. It prints `receipt_outcome`,
`followup_outcome`, `assessment`, registered results, follow-ups, and scope. Labels use those
mechanical results. The reference implementation bytes also match the historical fix directly.

The independent direct command, on another fresh copy of each candidate:

```text
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
```

The registered and follow-up files are copied into those test locations. An explicit author
and committer identity is set; global Git config is `/dev/null`, and system config is disabled.
The scratch `pack_audit` pytest hook records each execution result independently of the
harness's JUnit reader. The driver requires identical per-test outcomes and ordinary pytest
exit codes 0/1. Results above include the expected failures of parent and deliberately wrong
seeds; those failures are evidence, not infrastructure errors.

Retained scripts: `C:/Temp/codex-assessor-20261116/`; direct logs and independent result JSON:
`/var/tmp/codex-assessor-20261116/<task>/direct/`; harness XML:
`/var/tmp/codex-assessor-20261116/<task>/harness/<seed>/`.

Linux artifact checks:

```text
python3 /mnt/c/Temp/codex-assessor-20261116/audit_pack.py
sha256sum -c MANIFEST.sha256
```

The audit checks every labelled input hash, all five parent bytes, exact reference implementation
bytes, registered-test/helper AST equality (only T2's named substitution), import boundaries,
Python syntax, patch scope, lack of missing evidence, and requirement lengths. It passed for
T1–T4; word counts including headings/approval markers are 75, 80, 85, and 83. The manifest
covers every pack file except itself. No result depends on a hash of its own label file.
