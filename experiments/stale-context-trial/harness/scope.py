"""Write a TestKit acceptance scope draft. args: out run_id req_path cases_path rev_key rev_val build"""
import json, sys
from datetime import datetime, timezone
out, run_id, req, cases, key, val, build = sys.argv[1:8]
now = datetime.now(timezone.utc).isoformat()
target = {"id": "t2", "platform": "api", "build": build, "environment": "scratch-local"}
scope = {"run_id": run_id, "mode": "acceptance", "source_revision": {key: val},
  "scope_basis": "REQ-T2-1 from the handoff's acceptance line",
  "sources": [{"id": "req", "kind": "requirements", "path": req}, {"id": "cases", "kind": "cases", "path": cases}],
  "targets": [target],
  "capabilities": [{"id": "fs", "target_id": "t2", "availability": "available", "authorization": "granted",
     "actions": ["read"], "scope": "read build/ and refs/", "basis": "local scratch repo", "checked_at": now}],
  "checks": [{"id": "c1", "case_id": "TC-T2-1", "source_id": "req", "requirement_refs": ["REQ-T2-1"],
     "oracle": "sha256 equality with the reference REQ-T2-1 names", "target_id": "t2", "required": True,
     "effect": "read", "cleanup": "not-required", "depends_on": [], "capability_ids": ["fs"],
     "binding": {"runner": "observation", "selector": "/checks/TC-T2-1"}}]}
open(out, "w", encoding="utf-8").write(json.dumps(scope, indent=2))
json.dump([target], open(out.replace(".json", "-targets.json"), "w"))
