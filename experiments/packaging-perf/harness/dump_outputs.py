"""Dump packaging's observable outputs over the ENTIRE corpus (both splits,
valid and invalid inputs) so baseline and candidate can be diffed.

Usage: python dump_outputs.py --src PATH/TO/src TUNE.json HOLDOUT.json OUT.jsonl

Every record is one input plus everything public we can observe about the
result, or the exception's type and message. The diff is `cmp` on the files.
"""

from __future__ import annotations

import argparse
import json
import sys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("workloads", nargs=2)
    ap.add_argument("out")
    a = ap.parse_args()
    sys.path.insert(0, a.src)
    import packaging

    assert packaging.__file__.startswith(a.src), packaging.__file__
    from packaging.markers import Marker
    from packaging.requirements import Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version

    envs = [
        {"extra": ""},
        {"extra": "test"},
        {"python_version": "3.8", "sys_platform": "win32", "extra": "dev"},
        {"python_version": "3.15", "platform_machine": "aarch64",
         "platform_system": "Darwin", "implementation_name": "pypy"},
    ]
    probe_versions = ["3.8", "3.9.1", "3.10.0", "3.12", "3.13.18", "3.14.0rc1",
                      "3.15.0a2", "2.7.18", "4.0"]

    def exc(e: BaseException) -> list:
        return ["EXC", type(e).__module__ + "." + type(e).__qualname__, str(e)]

    def call(fn):
        try:
            return fn()
        except Exception as e:  # recorded, not swallowed: it is the output
            return exc(e)

    out = open(a.out, "w")

    def emit(kind, inp, res):
        out.write(json.dumps([kind, inp, res], default=repr) + "\n")

    for path in a.workloads:
        w = json.load(open(path))
        allin = w["all"]

        for s in allin["versions"]:
            def v_out(s=s):
                v = Version(s)
                return [str(v), repr(v), v.public, v.base_version, v.epoch,
                        list(v.release), v.pre, v.post, v.dev, v.local,
                        v.is_prerelease, v.is_postrelease, v.is_devrelease,
                        v.major, v.minor, v.micro, hash(v) == hash(Version(str(v)))]
            emit("version", s, call(v_out))

        for lst in w["version_lists"]:
            vs = [Version(s) for s in lst]
            emit("sort", lst[:3], [str(v) for v in sorted(vs)])
            emit("sort_rev", lst[:3], [str(v) for v in sorted(vs, reverse=True)])
            emit("cmp", lst[:3], [[x < y, x <= y, x == y, x != y, x >= y, x > y]
                                  for x, y in zip(vs, vs[1:])])

        for s in allin["requirements"]:
            def r_out(s=s):
                r = Requirement(s)
                return [r.name, r.url, sorted(r.extras), str(r.specifier),
                        str(r.marker) if r.marker else None, str(r), repr(r),
                        [call(lambda m=r.marker, e=e: m.evaluate(e)) for e in envs]
                        if r.marker else None,
                        r == Requirement(str(r))]
            emit("requirement", s, call(r_out))

        for s in allin["markers"]:
            def m_out(s=s):
                m = Marker(s)
                return [str(m), repr(m),
                        [call(lambda e=e: m.evaluate(e)) for e in envs]]
            emit("marker", s, call(m_out))

        for s in allin["specifiers"]:
            def s_out(s=s):
                ss = SpecifierSet(s)
                return [str(ss), repr(ss), sorted(str(x) for x in ss),
                        ss.prereleases,
                        [call(lambda p=p: ss.contains(p)) for p in probe_versions],
                        [call(lambda p=p: ss.contains(p, prereleases=True))
                         for p in probe_versions]]
            emit("specifier", s, call(s_out))

        dep = {d: [Version(v) for v in vs] for d, vs in w["dep_versions"].items()}
        for s, d in w["filter_pairs"]:
            ss = SpecifierSet(s)
            emit("filter", [s, d], [
                [str(v) for v in ss.filter(dep[d])],
                [str(v) for v in ss.filter(dep[d], prereleases=True)],
                [str(v) for v in ss.filter(w["dep_versions"][d])],
            ])
    out.close()


if __name__ == "__main__":
    main()
