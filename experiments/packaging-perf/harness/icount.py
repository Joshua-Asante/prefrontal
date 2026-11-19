"""Instruction-count driver: one pass of a bench.py benchmark, for cachegrind.

Usage (see INSTRUCTION_COUNT_REGISTRATION.md for the registered command):
  PYTHONHASHSEED=0 valgrind --tool=cachegrind --cache-sim=no \
      --cachegrind-out-file=/dev/null PYTHON icount.py \
      --src SRC --workload SPLIT.json --bench NAME --mode {setup,full}

--mode setup runs imports, workload loading and all untimed preparation;
--mode full additionally runs exactly one pass of the timed region from
bench.py. Metric = I refs(full) - I refs(setup).

The prepare/timed bodies below mirror bench.py's run() functions line for
line (same inputs, same operations); bench.py is unchanged.
"""

from __future__ import annotations

import argparse
import json
import sys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--workload", required=True)
    ap.add_argument("--bench", required=True)
    ap.add_argument("--mode", required=True, choices=("setup", "full"))
    a = ap.parse_args()

    sys.path.insert(0, a.src)
    import packaging

    assert packaging.__file__.startswith(a.src), packaging.__file__
    from packaging.markers import Marker, UndefinedComparison
    from packaging.requirements import Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version

    w = json.load(open(a.workload))
    full = a.mode == "full"
    name = a.bench

    if name == "version_parse":
        data = w["versions"]
        if full:
            for s in data:
                Version(s)
    elif name == "version_sort":
        fresh = [[Version(s) for s in lst] for lst in w["version_lists"]]
        if full:
            for lst in fresh:
                sorted(lst)
    elif name == "specifier_filter":
        dep = {d: [Version(v) for v in vs] for d, vs in w["dep_versions"].items()}
        pairs = [(s, dep[d]) for s, d in w["filter_pairs"]]
        if full:
            for s, cands in pairs:
                list(SpecifierSet(s).filter(cands))
    elif name == "requirement_parse":
        data = w["requirements"]
        if full:
            for s in data:
                Requirement(s)
    elif name == "marker_evaluate":
        env = {"extra": ""}
        data = []
        for s in w["markers"]:
            try:
                Marker(s).evaluate(env)
            except UndefinedComparison:
                continue
            data.append(s)
        fresh = [Marker(s) for s in data]
        if full:
            for m in fresh:
                m.evaluate(env)
    else:
        raise SystemExit(f"unknown bench {name}")


if __name__ == "__main__":
    main()
