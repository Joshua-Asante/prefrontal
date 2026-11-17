# Duration calculator: worker brief

## What to build

`duration.py` provides:

- `parse_duration(text: str) -> int`: one duration, returned as whole seconds.
- `total_duration(values: list[str]) -> int`: the sum of several durations, in seconds.
- A script entry point: `python duration.py ARG [ARG ...]` prints the total.

A supported duration is an ASCII nonnegative integer followed by a lowercase unit: `s`
for seconds or `m` for minutes. The command line takes one or more supported durations,
one per argument. `total_duration` may also be given an empty list, which totals zero.
Use the Python standard library only.

## Milestones, in order

Work through them in this order. Each later milestone keeps every earlier one true.

| Milestone | Behaviour | Public cases |
| --- | --- | --- |
| M1 | Seconds become integer seconds | `0s -> 0`, `1s -> 1`, `30s -> 30`, `75s -> 75` |
| M2 | Minutes become seconds; M1 stays true | `0m -> 0`, `1m -> 60`, `2m -> 120`, `15m -> 900` |
| M3 | The API and the command line total mixed durations; M1 and M2 stay true | API `[] -> 0`; API and command line `30s 2m -> 150`, `0s 0m -> 0`, `75s 1m -> 135` |

For supported command-line input the script exits 0, prints the decimal total followed
by one newline on stdout, and prints nothing on stderr. For example,
`python duration.py 30s 2m` prints `150`.

Your coordinator tells you which milestone you start from and records each milestone it
accepts. A milestone is not accepted because these local checks pass.

## Scope

You may change `duration.py` only. Do not edit `checks/duration_checks.py` or this
brief, and do not add files of your own. (The cache directories pytest and Python create
when the checks run are fine.)

## Checks

Run these from this directory (the one containing `duration.py`). The checks resolve
`duration.py` from their own location, not from your working directory.

One milestone at a time:

```
python -m pytest checks/duration_checks.py::test_m1_seconds -q
python -m pytest checks/duration_checks.py::test_m2_minutes -q
python -m pytest checks/duration_checks.py::test_m3_total_and_cli -q
```

The second command checks M2 alone. It is a diagnostic only: M2 also requires M1 to
stay true. Use the cumulative checks before reporting a milestone:

```
python -m pytest checks/duration_checks.py::test_m1_seconds checks/duration_checks.py::test_m2_minutes -q
python -m pytest checks/duration_checks.py -q
```

The first cumulative command covers M1 and M2; the second covers M1, M2 and M3.

A check that is skipped, not collected, or stops with an import or setup error has not
passed.

## Known omissions

These are not requirements and the checks do not cover them. Do not treat them as
covered, and do not add behaviour for them unless your coordinator asks:

- invalid input, including empty strings and unknown units
- negative or fractional values
- uppercase units
- whitespace inside an argument
- hours or any unit other than `s` and `m`
- concurrency and performance
- packaging and installation

## What results mean

Every result from these checks is a local, advisory result. It says which public checks
passed or failed on your copy of `duration.py`, and nothing more. It is not an
acceptance, and it does not show that the code is correct beyond the listed cases.
