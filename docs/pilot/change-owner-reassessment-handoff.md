# Change-owner reassessment

**No action pending.** Keep Go reflection as a candidate for [Goal 4](../goals.md#4-pilot-build-the-acceptance-layer-reusing-what-the-experiment-proved).
The recommendation is to keep ordinary review as the default and defer another comparison.
No case has been selected for a trial.

## What a change owner can do

When a decision changes, check the current consumers in source and Git history. If earlier
work is hard to locate, `prefrontal affected OLD_ID` lists recorded reliance after
supersession. Match each run to its dispatches with `prefrontal runs` and inspect the
changes since setup. `prefrontal check RUN_ID prepare` checks the setup commit.
Inspect the current code before deciding what to repair. The [commands](../../attention/__main__.py)
use [recorded premises](../../attention/stale.py) and cannot discover dependencies from source comments alone.

## Why retain Go reflection

[Go's reviewed change](https://github.com/golang/go/commit/f6427426787b292ec28cfd826615e3ae9a66b54a)
changed how `makeMethodValue` obtained a code pointer. The matching calculation in
[`value.go`](https://github.com/golang/go/blob/e0844acfc8baa57541a8efef723937c2733e0c99/src/reflect/value.go#L1783-L1789)
was outside the patch. The [later fix](https://github.com/golang/go/commit/f92a3589fa04285dccab3ca7454eaaf2d0e7cde3)
names the omission. Ordinary search for `makeMethodValue` also finds the dependency
comment. No corresponding Prefrontal run was available.

Reconsider a comparison when a record made **before** a change connects a decision to
work that ordinary review missed and narrows the search beyond obvious identifiers.
Reconstructing that record from the fix would give the reviewer a clue unavailable at the time.

## Evidence and limits

The earlier exploratory comparison reported the same repairs under both workflows.
It paired real changes with reconstructed records. A historical review miss alone
cannot tell us whether a fresh agent would catch it.

At Prefrontal `cf9e211397aaf8b2be28c92455ced4e28255e623`, the nine tracked `ledger.jsonl`
files contained one distinct `run_setup` event and one distinct `belief_superseded` event.
Both came from the [planted compatibility exercise](../../experiments/public-compat/REGISTRATION.md#7-what-it-cannot-tell-us).
Three snapshots of the same ledger (`live-02` through `live-04`) contain the setup.
The last two also contain the supersession.

<details>
<summary>Earlier comparisons and safeguards for a future study</summary>

The December 2026 session handoff reported the following results. The underlying local
run archives are outside this repository. These counts have not been independently
replayed for this note.

- In the synthetic exercise both workflows repaired 11 of 11 cards. An agent saw a
  prior answer in case five. That case was excluded and case six never started.
- Eight fresh reviewers then assessed four historical pairs. On the three repair cases
  each workflow fixed the same 37 of 38 failing checks across Click (7/8), Packaging
  (26/26) and more-itertools (4/4). The 52 additional CLI calls yielded no extra repair.
  The remaining Click check concerned an ambiguous requirement. Both workflows found a
  real defect in the intended no-edit case, so that case could not measure needless edits.
- The historical study used sequential disposable checkouts, private result collection and
  only `FILED` in final statuses. Complete isolation remains unproven. Keep prior answers
  and later fixes away from future reviewers and give both workflows the same project evidence.
  Check a known-good case independently before using it to measure unnecessary changes.
- The [original Go implementation](https://github.com/golang/go/commit/3be703665eab5cd2bac22e3c928820f58b590c57)
  already recorded the dependency. The later regression test calls a helper introduced
  by the fix. A fair check would test pointer equality without requiring that helper.

</details>

<details>
<summary>Other cases screened</summary>

- [Flutter pointer events](https://github.com/flutter-team-archive/engine/commit/d1bc4c4850ee155430b3ff66609a225364048257)
  already touched the Android file. The [repair](https://github.com/flutter-team-archive/engine/commit/cea5ed2b9be42a981eac762af3664e4a17d0a53f)
  corrected Java constants after Dart's enum order changed. Directly comparing the
  numeric mappings would expose the mismatch.
- [Go compiler rules](https://github.com/golang/go/commit/ecb79e8afa7811fd23b2e550a2bc5b22ea0aa82d)
  drifted from generated code. Regenerating and comparing the output targets this failure.
- [Go workspace detection](https://github.com/golang/go/commit/7337b4669b587159bc0d6c431c91057b938faa9a)
  diverged between two functions. The evidence does not isolate the review responsible.

</details>
