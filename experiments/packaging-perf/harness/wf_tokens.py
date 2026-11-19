"""Sum token usage over a workflow's agent transcripts. Prints JSON."""
import glob, json, os, sys
D = sys.argv[1]
tot = {"input": 0, "cache_create": 0, "cache_read": 0, "output": 0}
agents = {}
for f in sorted(glob.glob(D + "/agent-*.jsonl")):
    a = {"input": 0, "cache_create": 0, "cache_read": 0, "output": 0, "first": None, "last": None}
    seen = set()
    for line in open(f):
        try: e = json.loads(line)
        except Exception: continue
        ts = e.get("timestamp")
        if ts: a["first"] = a["first"] or ts; a["last"] = ts
        m = e.get("message")
        if e.get("type") != "assistant" or not isinstance(m, dict) or "usage" not in m: continue
        mid = m.get("id")  # one API response can be split across several lines
        if mid in seen: continue
        seen.add(mid)
        u = m["usage"]
        a["input"] += u.get("input_tokens", 0); a["output"] += u.get("output_tokens", 0)
        a["cache_read"] += u.get("cache_read_input_tokens", 0); a["cache_create"] += u.get("cache_creation_input_tokens", 0)
    meta = json.load(open(f[:-6] + ".meta.json")) if os.path.exists(f[:-6] + ".meta.json") else {}
    a["label"] = meta.get("description")
    agents[os.path.basename(f)] = a
    for k in tot: tot[k] += a[k]
tot["all"] = sum(tot.values()); tot["excl_cache_read"] = tot["all"] - tot["cache_read"]
print(json.dumps({"agents": agents, "total": tot}, indent=1))
