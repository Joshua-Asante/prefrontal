# Duration fixture: coordinator staging notes

A tiny duration calculator for rehearsing worker replacement across a three-milestone
chain (spec case D13 and chain case C3, locally). This directory is coordinator material.
Workers receive only the export described below; they must not be pointed at this
directory, this repository, or its history.

This is a local preparation fixture. It has no acceptance runtime, receipts, ledger,
registration or permission enforcement, and nothing here shows that any system refused
to advance a chain. Every result it produces is a local observation.

## Layout

| Path | What it is | Exported to workers |
| --- | --- | --- |
| `project/duration.py` | Runnable incorrect baseline: both functions return zero | Yes, as `duration.py` |
| `project/BRIEF.md` | Worker brief: requirements, milestone order, commands, scope, omissions | Yes, as `BRIEF.md` |
| `checks/duration_checks.py` | The three public milestone checks | Yes, as `checks/duration_checks.py` |
| `seeds/*.py.txt` | Complete candidate sources for staging | No |
| `export.py` | The allowlist exporter | No |
| `README.md` | These notes | No |

The meta-tests are in `tests/test_duration_fixture.py`.

## Exporting a worker directory

```
python harness/fixture/duration/export.py --destination PATH
```

The export holds exactly `duration.py`, `checks/duration_checks.py` and `BRIEF.md`,
copied byte for byte from the explicit source paths in `export.py`. It is not a
recursive copy or a clone, so seeds, these notes, the tests and Git history are not in
it. The destination must not exist; an existing path, including a symlink, is refused
with a nonzero exit and is left untouched. There is no option to export a seed.

`test_export_contains_only_worker_files` and `test_export_omits_coordinator_material`
check the export's file list and bytes.

**Isolation limit.** All agents run as one Windows user. Keeping seeds out of the export
prevents accidental disclosure only; a worker that goes looking can read this
repository. Shared-user filesystem access is not a security boundary.

## Public checks

| Test id | Milestone | Failure marker |
| --- | --- | --- |
| `test_m1_seconds` | M1: seconds | `M1 seconds` |
| `test_m2_minutes` | M2: minutes | `M2 minutes` |
| `test_m3_total_and_cli` | M3: API and command-line totals | `M3 total` (other M3 markers: `M3 empty total`, `M3 CLI exit`, `M3 CLI stdout`, `M3 CLI stderr`) |

The checks resolve `duration.py` from their own location (`Path(__file__).resolve().parents[1]`),
load it with `importlib`, and run the command line through `sys.executable` with a
10-second timeout. Their filename does not match `test_*.py` and they live outside
`tests/`, so ordinary discovery never collects them; they fail on the baseline on
purpose. Run them by explicit path.

## Seeds and the expected matrix

Each seed is a complete `duration.py`. Imports, docstring and command-line entry are
identical to the baseline; only the function bodies differ.

| Seed | Parser | Total | M1 | M2 | M3 |
| --- | --- | --- | --- | --- | --- |
| baseline (the export, unchanged) | always zero | zero | assertion fail | assertion fail | assertion fail |
| `seconds` | seconds only | zero | pass | assertion fail | assertion fail |
| `minutes_regression` | minutes only (labelled regression: M1 broken) | zero | assertion fail | pass | assertion fail |
| `both_units` | both units | zero | pass | pass | assertion fail |
| `complete` | both units | sum of parsed values | pass | pass | pass |

Cumulative runs: M1 and M2 together on `minutes_regression` give one failure (M1) and one
pass (M2), exit 1. All three on `complete` give three passes, exit 0. This shows that the
cumulative check set detects the planted regression. It does not test a chain state
machine.

`tests/test_duration_fixture.py` runs every cell and both cumulative runs in a fresh
export and a separate pytest subprocess, and reads each run's JUnit XML. A run counts
only if it has exactly the expected testcases, each expected failure is one assertion
failure whose message starts with `AssertionError: <marker>`, there are no errors or
skips, and the exit code is 0 for all-pass or 1 otherwise. Missing XML, import or setup
errors, skipped or uncollected tests, timeouts (30 seconds per run) and other exit codes
fail the meta-test.

## Staging a candidate by hand

Make a fresh export for each candidate and copy the seed over `duration.py` in it. Never
edit the export in place for a second candidate.

```
python harness/fixture/duration/export.py --destination reports/duration-fixture-preparation/stage-seconds
copy harness\fixture\duration\seeds\seconds.py.txt reports\duration-fixture-preparation\stage-seconds\duration.py
python -m pytest reports/duration-fixture-preparation/stage-seconds/checks/duration_checks.py::test_m1_seconds -q --junitxml=reports/duration-fixture-preparation/stage-seconds-m1.xml
```

(`cp` in place of `copy` in a POSIX shell.) `reports/` is gitignored. Run each command
on its own and keep each exit code; an expected failure must not be hidden by a later
successful command.

## Known omissions

The checks and the brief do not cover invalid input, negative or fractional values,
uppercase units, whitespace inside an argument, hours, concurrency, performance, or
packaging and installation. Nothing here claims they are covered.

## Before the later local rehearsal

Preparation does not start a rehearsal. A rehearsal needs, at minimum:

- reference checks authored independently by Codex, kept outside anything a worker can
  read; the public checks are not an independent assessment
- named fresh workers; the session that prepared this fixture has seen the seeds and is
  not eligible
- a pinned, approved version of the public checks
- coordinator-owned working-state records: the coordinator writes the accepted-state
  record and next-step brief at each handoff boundary (none is prepared here)
- time and resource bounds chosen by the operator (none are chosen here)
- an explicitly labelled regression injection, if `minutes_regression` is used

Combined acceptance of the rehearsal stays with the coordinator, and the operator
approves the experiment's criteria first. Passing these preparation tests supplies
neither.
