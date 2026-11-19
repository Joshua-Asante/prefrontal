"""pyperf benchmarks for packaging over the corpus workloads.

Usage:
  python -I bench.py --src PATH/TO/packaging/src --workload SPLIT.json \
      --bench NAME --processes 10 --values 3 --warmups 1 --loops 1 -o OUT.json

--src selects which packaging tree is imported (baseline or candidate);
the harness asserts the import came from there. Setup (loading, parsing
inputs that are not what is being timed, rebuilding objects so per-object
caches start cold) is excluded from the timed region.

Benchmarks (one pass over the whole split per loop):
  version_parse      Version(s) for every valid version string
  version_sort       sorted() of each project's list of fresh Version objects
  specifier_filter   list(SpecifierSet(spec).filter(dep_versions)) per
                     (requirement specifier, dependency) pair; candidate
                     versions are Version objects shared across pairs
  requirement_parse  Requirement(s) for every valid requires_dist string
  marker_evaluate    fresh Marker objects, .evaluate({"extra": ""})
"""

from __future__ import annotations

import json
import sys
import time

import pyperf

BENCHES = (
    "version_parse",
    "version_sort",
    "specifier_filter",
    "requirement_parse",
    "marker_evaluate",
)


def add_args(cmd, args):
    cmd.extend(("--src", args.src, "--workload", args.workload, "--bench", args.bench))


def main() -> None:
    runner = pyperf.Runner(add_cmdline_args=add_args)
    runner.argparser.add_argument("--src", required=True)
    runner.argparser.add_argument("--workload", required=True)
    runner.argparser.add_argument("--bench", required=True, choices=BENCHES)
    args = runner.parse_args()

    sys.path.insert(0, args.src)
    import packaging

    assert packaging.__file__.startswith(args.src), packaging.__file__
    from packaging.markers import Marker, UndefinedComparison
    from packaging.requirements import Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version

    w = json.load(open(args.workload))
    pc = time.perf_counter
    name = args.bench
    meta = {"packaging_src": args.src, "workload": args.workload}

    if name == "version_parse":
        data = w["versions"]

        def run(loops):
            total = 0.0
            for _ in range(loops):
                t0 = pc()
                for s in data:
                    Version(s)
                total += pc() - t0
            return total

    elif name == "version_sort":
        lists = w["version_lists"]

        def run(loops):
            total = 0.0
            for _ in range(loops):
                fresh = [[Version(s) for s in lst] for lst in lists]
                t0 = pc()
                for lst in fresh:
                    sorted(lst)
                total += pc() - t0
            return total

    elif name == "specifier_filter":
        dep = {d: [Version(v) for v in vs] for d, vs in w["dep_versions"].items()}
        pairs = [(s, dep[d]) for s, d in w["filter_pairs"]]

        def run(loops):
            total = 0.0
            for _ in range(loops):
                t0 = pc()
                for s, cands in pairs:
                    list(SpecifierSet(s).filter(cands))
                total += pc() - t0
            return total

    elif name == "requirement_parse":
        data = w["requirements"]

        def run(loops):
            total = 0.0
            for _ in range(loops):
                t0 = pc()
                for s in data:
                    Requirement(s)
                total += pc() - t0
            return total

    elif name == "marker_evaluate":
        env = {"extra": ""}
        data = []
        for s in w["markers"]:
            try:
                Marker(s).evaluate(env)
            except UndefinedComparison:
                continue
            data.append(s)
        meta["markers_evaluable"] = str(len(data))

        def run(loops):
            total = 0.0
            for _ in range(loops):
                fresh = [Marker(s) for s in data]
                t0 = pc()
                for m in fresh:
                    m.evaluate(env)
                total += pc() - t0
            return total

    runner.bench_time_func(name, run, metadata=meta)


if __name__ == "__main__":
    main()
