"""Challenge the returned test against six single faults in disposable module copies."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from .packets import packet

# Only the inspected test may run. Production and worker files remain untouched.
TEST = "17ff2e874de252e5521ebfabca30043e2ad4c32a30ae526ff4c624f01286d4d0"
FAULTS = {
    "verdict": ('verdict=body["verdict"]', 'verdict="right_catch"'),
    "quotation": ('words=body["words"]', 'words="changed"'),
    "dispatch receipt": (
        "return _receipt(state, recorded, point, commit, flags, recorded.premises, False)",
        "result = _receipt(state, recorded, point, commit, flags, recorded.premises, False)\n"
        "    return replace(result, flags=()) if state.rulings else result"),
    "affected runs": ("return receipts\n", "return [] if state.rulings else receipts\n"),
    "dispatch": ("if receipt.disposition == HOLD:",
                 "if receipt.disposition == HOLD and not state.rulings:"),
    "missing words": (
        "body = _check_body(kind, body, seq)",
        'if kind == HOLD_RULING:\n        body = {"words": "unstated", **body}\n'
        "    body = _check_body(kind, body, seq)"),
}


def run():
    data = json.loads(Path(__file__).with_name("observations.json").read_bytes())
    test = data["hold"]["files"]["test_hold.py"].encode()
    if hashlib.sha256(test).hexdigest() != TEST:
        raise ValueError("Unrecognized test")
    files = packet("hold")
    files["test_hold.py"] = test
    original = files["attention/stale.py"].decode()
    with TemporaryDirectory() as tmp:
        for name, contents in files.items():
            path = Path(tmp, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents)
        for label, fault in [("original", None), *FAULTS.items()]:
            if fault and original.count(fault[0]) != 1:
                raise ValueError(label)
            code = original.replace(*fault) if fault else original
            Path(tmp, "attention/stale.py").write_bytes(code.encode())
            result = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "pytest",
                                     "-p", "no:cacheprovider", "-q", "--tb=short", "test_hold.py"],
                                    cwd=tmp, capture_output=True, timeout=90, encoding="utf8")
            print(label, result.stdout.strip().splitlines()[-1], flush=True)
            expected = ("ruling_requires_operator_words" if label == "missing words"
                        else "wrong_hold_is_record_only")
            if fault:
                if (result.returncode != 1 or "1 failed, 1 passed" not in result.stdout
                        or "FAILED test_hold.py::test_" + expected not in result.stdout
                        or not any(s in result.stdout for s in ("AssertionError", "assert ", "DID NOT RAISE"))):
                    raise ValueError((label, result.stdout))
            elif result.returncode or "2 passed" not in result.stdout:
                raise ValueError((label, result.stdout))


if __name__ == "__main__":
    run()
