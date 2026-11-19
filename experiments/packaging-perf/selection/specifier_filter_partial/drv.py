import json, sys, os, time
src = sys.argv[1]; N = int(sys.argv[2]); passes = int(sys.argv[3])
sys.path.insert(0, src)
import packaging
assert packaging.__file__.startswith(src), packaging.__file__
from packaging.specifiers import SpecifierSet
from packaging.version import Version
w = json.load(open(os.environ.get("WL", "/tmp/claude-0/-home-user-prefrontal/f1378df8-e4d0-59aa-a934-16f14ea6b141/scratchpad/data/split/tune.json")))
fp = w["filter_pairs"][:N]
need = {d for s, d in fp}
dep = {d: [Version(v) for v in vs] for d, vs in w["dep_versions"].items() if d in need}
pairs = [(s, dep[d]) for s, d in fp]
del w
# warm pass (pyperf warmup) populates per-Version key caches
out = []
for s, cands in pairs:
    out.append(list(SpecifierSet(s).filter(cands)))
if os.environ.get("CHECK"):
    import hashlib
    print(hashlib.sha256(repr([[str(v) for v in o] for o in out]).encode()).hexdigest())
t0 = time.perf_counter()
for _ in range(passes):
    for s, cands in pairs:
        list(SpecifierSet(s).filter(cands))
if os.environ.get("TIME"): print(time.perf_counter() - t0)
