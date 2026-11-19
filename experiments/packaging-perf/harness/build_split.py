"""Split the raw corpus 70/30 by project and write workload files.

Usage: python build_split.py RAW_CORPUS OUT_DIR
Run with the BASELINE packaging installed: it is used only to drop inputs
that baseline rejects from the timed workloads (all inputs, valid or not,
go into the correctness diff separately).

The split is by project. Seed is fixed below and recorded in split_meta.json.

Known isolation defect (found by Codex review, 2026-11-19; left in place
because changing it now would change benchmark inputs after results were seen):
`dep_versions` is built from ALL projects, so each split's specifier_filter
workload ("dep_versions", used with "filter_pairs") includes release versions
of projects from the OTHER split. The tune file holds 60,962 versions from 784
held-out projects. Every other workload key holds only its own split's projects.
A future run should build dependency candidates within each split.
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

from packaging.markers import InvalidMarker, Marker
from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

SEED = 20261118
TUNE_FRACTION = 0.70


def ok(fn, s) -> bool:
    try:
        fn(s)
    except (InvalidVersion, InvalidRequirement, InvalidSpecifier, InvalidMarker):
        return False
    return True


def main() -> None:
    raw = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)

    names = sorted(raw)
    rng = random.Random(SEED)
    rng.shuffle(names)
    cut = round(len(names) * TUNE_FRACTION)
    splits = {"tune": names[:cut], "holdout": names[cut:]}

    # Valid versions of every corpus project, keyed by canonical name, for
    # specifier filtering (a requirement's specifier filters its dependency's
    # releases, as a resolver does). NOTE: spans both splits; see the
    # isolation defect in the module docstring.
    dep_versions = {
        canonicalize_name(n): [v for v in raw[n]["versions"] if ok(Version, v)]
        for n in names
    }

    meta = {"seed": SEED, "tune_fraction": TUNE_FRACTION, "projects": len(names)}
    for split, projects in splits.items():
        versions_all, version_lists = [], []
        reqs_all, markers_all, specs_all, filter_pairs = [], [], [], []
        for p in projects:
            d = raw[p]
            versions_all.extend(d["versions"])
            valid = [v for v in d["versions"] if ok(Version, v)]
            if len(valid) > 1:
                version_lists.append(valid)
            reqs_all.extend(d["requires_dist"])
            specs_all.extend(d["requires_python"])
            for r in d["requires_dist"]:
                if ";" in r:
                    markers_all.append(r.split(";", 1)[1].strip())
                try:
                    req = Requirement(r)
                except InvalidRequirement:
                    continue
                dv = dep_versions.get(canonicalize_name(req.name))
                if dv and str(req.specifier):
                    filter_pairs.append([str(req.specifier), canonicalize_name(req.name)])
        w = {
            # All inputs, for the correctness diff.
            "all": {
                "versions": versions_all,
                "requirements": reqs_all,
                "markers": markers_all,
                "specifiers": specs_all + [s for s, _ in filter_pairs],
            },
            # Valid-under-baseline inputs, for timing.
            "versions": [v for v in versions_all if ok(Version, v)],
            "version_lists": version_lists,
            "requirements": [r for r in reqs_all if ok(Requirement, r)],
            "markers": [m for m in markers_all if ok(Marker, m)],
            "filter_pairs": [p for p in filter_pairs if ok(SpecifierSet, p[0])],
        }
        deps = sorted({d for _, d in w["filter_pairs"]})
        w["dep_versions"] = {d: dep_versions[d] for d in deps}
        (out / f"{split}.json").write_text(json.dumps(w))
        meta[split] = {
            "projects": len(projects),
            **{k: len(v) for k, v in w["all"].items()},
            "timed_versions": len(w["versions"]),
            "timed_version_lists": len(w["version_lists"]),
            "timed_requirements": len(w["requirements"]),
            "timed_markers": len(w["markers"]),
            "timed_filter_pairs": len(w["filter_pairs"]),
            "filter_pair_candidate_versions": sum(
                len(w["dep_versions"][d]) for _, d in w["filter_pairs"]
            ),
        }
    (out / "split_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
