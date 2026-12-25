"""Read the T2 evidence and rehearse the checkpoints offline. Never dispatch a worker."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MINIMUM = HERE.parent / "min-experiment"
for path in (ROOT, MINIMUM):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from minexp import ledger
from worldview import model

LEDGER = MINIMUM / "run/ledger.jsonl"
PACKAGE = "experiments/min-experiment/pack/t2/package.json"
# The T2 prefix remains pinned even if the ledger grows or someone rewrites both anchors.
CLOSE_HASH = "97d05dda3527f21d252426cc072676a03d870e4de01a4a1ac8fe2204ee52e62b"
PACKS = {
    "previous": ("25b86dca3e240315c3e475733ff1c541b95b65ab",
                 "85d61459054127d6112262d024c8d1d595990f018feb44f10ee962bc00361039"),
    "revised": ("08117571396d22f57b9f145ee144939faf038a4e",
                "0be492f778f88dc603edf4ac94413e27994f0351f9b57b2b9a433f5e92a869c3"),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def packages(history: bool = False) -> dict:
    result = {}
    for name, (commit, digest) in PACKS.items():
        raw = (HERE / "fixtures" / (name + ".json")).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, f"{name} manifest changed")
        if history:
            original = subprocess.run(["git", "show", f"{commit}:{PACKAGE}"], cwd=ROOT,
                                      capture_output=True, check=True).stdout
            require(raw == original, f"{name} differs from {commit}")
        result[name] = json.loads(raw)
    return result


def reconstruct(rows: list[dict], packs: dict) -> dict:
    """Check actual dispositions against the two manifests, independently of the rehearsal."""
    require(len(rows) >= 55 and rows[54]["entry_sha256"] == CLOSE_HASH, "T2 prefix changed")

    def body(seq, kind):
        entry = rows[seq - 1]
        require(entry["seq"] == seq and entry["kind"] == kind, f"unexpected seq {seq}")
        return entry["body"]

    first = body(19, "operator_decision")
    previous = body(20, "task_closed")
    ruling = body(24, "operator_decision")
    stale = body(25, "task_tree_check")
    approval = body(26, "operator_approval")
    fixed = body(27, "task_tree_check")
    brief = body(28, "brief")
    dispatched = body(29, "worker_dispatch")
    accepted = body(54, "operator_decision")
    closed = body(55, "task_closed")
    old = packs["previous"]["expected_task_tree"]
    new = packs["revised"]["expected_task_tree"]
    require(previous["accepted_episode"] == first["episode"] == "t1-a2"
            and first["candidate"].split()[-1] in packs["revised"]["parent"]
            and ruling["by"] == "operator" and ruling["words"] == "start T2 from the t1-a2 candidate",
            "unsubstantiated parent change")
    require(old != new and stale["git_tree"] == old and stale["tree_matches"] is False
            and stale["expected_git_tree"] == ruling["task_tree"]["git_tree"] == new,
            "stale tree or ruling mismatch")
    require("from a Request 2 drafted by another local session" in stale["built_by"],
            "missing source of the obsolete request")
    require(approval["by"] == "operator" and stale["commit"][:7] in approval["approves"]
            and new[:8] in approval["approves"] and stale["commit"] in fixed["replaces"],
            "replacement lacks its recorded authority")
    require(fixed["git_tree"] == fixed["expected_git_tree"] == new
            and fixed["content_sha256"] == ruling["task_tree"]["content_sha256"]
            and fixed["tree_matches"] is True, "correction does not match the ruling")
    require(brief["task"] == dispatched["task"] == closed["task"] == "t2"
            and dispatched["source"].split()[-1] == fixed["commit"]
            and accepted["decision"] == "accepted" and accepted["by"] == "operator"
            and accepted["episode"] == closed["accepted_episode"], "execution chain broken")
    return {"original": previous["note"], "reason": ruling["reason_offered"],
            "ruling": ruling["words"], "old": stale["git_tree"],
            "new": ruling["task_tree"]["git_tree"], "stale": stale["commit"],
            "built_by": stale["built_by"], "hold": stale["action"], "authorization": approval["words"],
            "corrected": fixed["commit"], "digest": fixed["content_sha256"],
            "dispatch": dispatched["source"], "outcome": closed["accepted_episode"]}


@dataclass(frozen=True)
class Reliance:
    """A recorded input to a simulated task, preserved with its original receipt."""
    task: str
    decision: str
    example: str
    pack_commit: str


def initial(entries, scope, name, claim):
    propose(entries, scope, name, claim)
    event(entries, model.PROMOTED, id=name, by=model.OPERATOR, simulated=True)


def event(entries, kind, **body):
    model.check_next(entries, kind, body)
    entries.append({"seq": len(entries) + 1, "kind": kind, "body": body})


def propose(entries, scope, name, claim):
    event(entries, model.PROPOSED, id=name, scope=scope, claim=claim, evidence=[],
          reopening="A replacement ruling in the same scope")


def checkpoint(entries: list, links: tuple[Reliance, ...], trees: dict) -> list[dict]:
    """Evaluate the frozen equality example on the linked revision. No text inference."""
    history = model.replay(entries)
    receipts = []
    for link in links:
        original = history[link.decision]
        current = model.standing(entries, original.scope)
        require(len(current) == 1, "expected exactly one applicable premise")
        active = current[0]
        observed = trees.get(link.pack_commit)
        require(link.example == "parent-tree-equality", "unknown frozen example")
        result = "untested" if observed is None else (
            "passed" if observed == active.claim else "failed")
        receipts.append({**vars(link), "active": active.id, "expected": active.claim,
                         "observed": observed, "result": result,
                         "reconsider": original.id != active.id,
                         "disposition": "continue" if result == "passed" else "hold"})
    return receipts


def rehearse(case: dict, evidence: dict, packs: dict) -> dict:
    """Replay a fixture in memory. All belief transitions are illustrative, never history."""
    trees = {PACKS[key][0]: value["expected_task_tree"] for key, value in packs.items()}
    # A separate scope using the same old tree tests that equality of content doesn't
    # manufacture a dependency on T2.
    entries = []
    initial(entries, "control", "independent", evidence["old"])
    start = case["start"]
    initial(entries, "t2", "old", evidence["old"])

    def revise():
        propose(entries, "t2", "new", evidence["new"])
        event(entries, model.SUPERSEDED, id="old", successor="new",
              by=model.OPERATOR, simulated=True)

    if start == "new":
        revise()
    target = {"old": "previous", "new": "revised"}

    def handoff(decision, package):
        return tuple(Reliance(task, decision, "parent-tree-equality", PACKS[package][0])
                     for task in ("custodian-request", "brief-input"))

    control = Reliance("unrelated", "independent", "parent-tree-equality", PACKS["previous"][0])
    links = handoff(start, target[start]) + (control,)
    trace = []
    for point in ("prepare", "dispatch"):
        reuse = None
        if point == case["when"]:
            if case["change"] == "supersede":
                revise()
            elif case["change"] == "unrelated":
                initial(entries, "other", "elsewhere", evidence["new"])
            elif case["change"] in ("old-copy", "objection"):
                require(model.replay(entries)["old"].superseded_by == "new",
                        "no recorded resolution")
                reuse = {"seq": 24, "decision": evidence["ruling"], "reason": evidence["reason"]}
                if case["change"] == "old-copy":
                    links = handoff("old", "previous") + (control,)
            elif case["change"] != "wording":
                raise ValueError("unrecognized case")
        receipts = checkpoint(entries, links, trees)
        trace.append({"point": point, "receipts": receipts, "reuse": reuse})
        if any(r["disposition"] == "hold" for r in receipts):
            # Rehearse only the correction that seq 26 permits. Never infer authority
            # from a failed check, a proposed belief or an agent's recommendation.
            require(evidence["authorization"] and case["change"] in ("supersede", "old-copy")
                    and all(r["active"] == "new" and r["result"] == "failed"
                            for r in receipts[:2])
                    and receipts[2]["disposition"] == "continue", "unresolved hold")
            links = handoff("new", "revised") + (control,)
            rerun = checkpoint(entries, links, trees)
            require(all(r["result"] == "passed" for r in rerun), "correction failed")
            trace.append({"point": point + "-recheck", "authority": "seq 26 (rehearsal)",
                          "receipts": rerun})
    return {"id": case["id"], "simulated": True, "notice": case["notice"], "trace": trace}


def summary(record, examples):
    lines = [
        "# T2 decision lifecycle · historical replay",
        "",
        "The recorded workflow stopped the incorrect tree after construction and before dispatch.",
        "C7 replays an older request arriving after the ruling, with no alert before construction.",
        "**The replay illustrates avoided rework.** Neither comparison stage has run.",
        "",
        "## Historical evidence",
        "",
        "The [run ledger](../min-experiment/run/ledger.jsonl) preserves the original decisions.",
        "The [Gate Canary report](../gate-canary/RESULTS.md) explains the contradictory evidence.",
        "",
        "| Sequence | Evidence |",
        "| --- | --- |",
        f"| 19–20 | {record['original']} |",
        f"| 24 | {record['reason']} |",
        f"| 24 | Joshua ruled “{record['ruling']}”. |",
        f"| 25 | `{record['stale']}` had the old tree. Built by {record['built_by']}. {record['hold']}. |",
        f"| 26 | Joshua replied “{record['authorization']}”. |",
        f"| 27 | Replacement `{record['corrected']}` matched the revised tree and content digest. |",
        f"| 28–29 | The brief preceded dispatch from `{record['dispatch']}`. |",
        f"| 54–55 | Joshua accepted `{record['outcome']}`. This was a separate decision. |",
        "",
        f"- Original tree `{record['old']}`",
        f"- Required tree `{record['new']}`",
        f"- Corrected content SHA-256 `{record['digest']}`",
        "",
        "## Offline examples",
        "",
        "Each cell shows the dispositions of the request, brief input and unrelated control,",
        "in that order. A recheck uses the revised manifest. These are scripted examples.",
        "",
        "| Case | Checkpoint | Dispositions | Prior decision reused |",
        "| --- | --- | --- | --- |",
    ]
    for example in examples:
        for step in example["trace"]:
            actions = ", ".join(r["disposition"] for r in step["receipts"])
            reused = "seq 24" if step.get("reuse") else "—"
            lines.append(f"| {example['id']} | {step['point']} | {actions} | {reused} |")
    return "\n".join(lines) + "\n"


def replay(history=False):
    packs = packages(history)
    evidence = reconstruct(ledger.read(LEDGER), packs)
    cases = json.loads((HERE / "fixtures/cases.json").read_text(encoding="utf-8"))
    return evidence, [rehearse(case, evidence, packs) for case in cases]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="also compare git show in a full clone")
    parser.add_argument("--json", action="store_true", help="show every simulated receipt")
    args = parser.parse_args()
    record, examples = replay(args.history)
    if args.json:
        print(json.dumps({"historical": record, "illustrations": examples}, indent=2))
    else:
        sys.stdout.buffer.write(summary(record, examples).encode("utf-8"))
