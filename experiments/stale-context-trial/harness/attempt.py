"""Write an attempt draft. args: out check status evidence_path collected_at started_at build"""
import json, sys
from datetime import datetime, timezone
out, check, status, ev, collected, started, build = sys.argv[1:8]
json.dump({"id": "attempt-1", "check_id": check,
  "target": {"id": "t2", "platform": "api", "build": build, "environment": "scratch-local"},
  "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(), "status": status,
  "cleanup_status": "not-required",
  "evidence": [{"path": ev, "collector": "harness/observe.py", "collected_at": collected}]},
  open(out, "w", encoding="utf-8"), indent=2)
