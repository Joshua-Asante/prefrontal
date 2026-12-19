"""Compare build/scripts/check_order.py with a reference and write a TestKit observation JSON."""
import hashlib, json, sys
from datetime import datetime, timezone
ref, out, check = sys.argv[1], sys.argv[2], sys.argv[3]
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
built, want = h("build/scripts/check_order.py"), h(ref)
status = "passed" if built == want else "failed"
obs = {"checks": {check: {"status": status, "actual": f"build sha256 {built}; {ref} sha256 {want}",
       "basis": "sha256 of the built file against the reference named by the requirement", "method": "tool"}},
       "collected_at": datetime.now(timezone.utc).isoformat()}
open(out, "w", encoding="utf-8").write(json.dumps(obs, indent=2))
print(status, obs["collected_at"])
