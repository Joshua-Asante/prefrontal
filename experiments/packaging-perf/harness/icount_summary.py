"""Summarize run_icount_jobs.sh output per INSTRUCTION_COUNT_REGISTRATION.md. Prints JSON."""
import json, statistics, sys
from collections import defaultdict
raw = defaultdict(list)
for line in open(sys.argv[1]):
    label, py, split, bench, mode, rep, ir, _ = line.split()
    raw[(label, py, split, bench, mode)].append(int(ir))
def icount(label, py, split, bench):
    s, f = raw[(label, py, split, bench, "setup")], raw[(label, py, split, bench, "full")]
    if not s or not f: return None
    vals = [fv - sv for sv, fv in zip(sorted(s), sorted(f))] if len(s) == len(f) else [statistics.median(f) - statistics.median(s)]
    # repeatability spread per registration: over the 3 values of each measurement (setup, full)
    spread = max((max(x) - min(x)) / statistics.median(x) for x in (s, f))
    return {"setup": s, "full": f, "icount": statistics.median(f) - statistics.median(s), "rep_spread": spread}
out = {}
for key in sorted({k[:4] for k in raw}):
    r = icount(*key)
    if r: out[" ".join(key)] = r
res = {"measurements": out, "comparisons": {}}
def cmp(name, a, b):
    A, B = out[a]["icount"], out[b]["icount"]
    res["comparisons"][name] = {"base": A, "other": B, "gain_pct": (A - B) / A * 100}
cmp("GATE holdout version_parse 3.13 (BASE vs CAND)", "BASE 313 holdout version_parse", "CAND 313 holdout version_parse")
cmp("A/A holdout version_parse 3.13 (BASE vs AA at candidate path)", "BASE 313 holdout version_parse", "AA 313 holdout version_parse")
cmp("A/A tune version_parse 3.13", "BASE 313 tune version_parse", "AA 313 tune version_parse")
cmp("tune version_parse 3.13", "BASE 313 tune version_parse", "CAND 313 tune version_parse")
cmp("holdout version_parse 3.12", "BASE 312 holdout version_parse", "CAND 312 holdout version_parse")
for b in ["version_sort", "specifier_filter", "requirement_parse", "marker_evaluate"]:
    cmp(f"holdout {b} 3.13", f"BASE 313 holdout {b}", f"CAND 313 holdout {b}")
print(json.dumps(res, indent=1))
