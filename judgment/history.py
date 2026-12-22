"""Replay the advisory events in one checked project ledger. No I/O or job control."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime

from attention import stale

from .decision import Progress, judge
from .validation import choice, fields, instant, names, number, revision, text

KIND = "judgment_v1"


def instruction(data: dict) -> None:
    fields(data, "version direction source", name="instruction")
    number(data["version"], "instruction version", 1)
    choice(data["direction"], "work stop reopen", "direction")
    text(data["source"], "instruction source")


@dataclass
class Allowance:
    limit: int
    attempts: dict[str, dict] = field(default_factory=dict)
    conflicts: list[str] = field(default_factory=list)
    last_change_seq: int = 0

    def add(self, event: dict) -> bool:
        fields(event, "type scope id variant outcome ref", name="attempt")
        identity = text(event["id"], "attempt identity")
        text(event["variant"], "variant")
        text(event["ref"], "attempt reference")
        choice(event["outcome"], "started completed failed abandoned", "attempt outcome")
        previous = self.attempts.get(identity)
        if previous:
            same = all(previous[k] == event[k] for k in ("scope", "variant"))
            if same and event["outcome"] in ("started", previous["outcome"]):
                return True
            if not same or previous["outcome"] != "started":
                self.conflicts.append(f"Conflicting attempt {identity}")
                return False
        self.attempts[identity] = event
        return False


@dataclass
class Task:
    plan: dict
    allowance: Allowance
    stop: dict | None = None
    actions: dict[str, dict] = field(default_factory=dict)
    reports: set[tuple] = field(default_factory=set)
    observations: dict[str, dict] = field(default_factory=dict)
    candidate_preexisting: bool = False
    findings: list[dict] = field(default_factory=list)
    confirmations: list[dict] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    duplicates: int = 0
    last_change_seq: int = 0

    @property
    def current(self) -> dict:
        return self.stop or self.plan["instruction"]

    @property
    def exited(self) -> bool:
        if not self.stop:
            return False
        action = self.actions[f"stop/{self.stop['version']}"]
        return (action["effect"] or {}).get("outcome") == "stopped"

    def update(self, event: dict) -> bool:
        newer = event["instruction"]
        old = self.current
        if event["budget"] != self.plan["budget"]:
            raise ValueError("a new plan cannot replace or reset the shared budget")
        if self.observations and event["facts"].get("batch") != self.plan["facts"].get("batch"):
            raise ValueError("cannot change the batch after observations")
        previous, revised = self.plan["facts"], event["facts"]
        started = self.allowance.attempts or self.observations or "finding" in previous
        if started and ("commitment" in previous or "finding" in previous):
            for key in ("commitment", "stakes", "work", "deadline"):
                if previous.get(key) != revised.get(key):
                    raise ValueError(f"cannot change commitment {key} after testing starts")
        if "finding" in previous and "finding" not in revised:
            raise ValueError("cannot erase a finding after testing starts")
        if newer["version"] < old["version"]:
            raise ValueError("old instruction version")
        if self.stop:
            if newer["direction"] != "reopen" or newer["version"] <= old["version"]:
                raise ValueError("a stop requires explicit newer authority to reopen")
            if not self.exited:
                raise ValueError("confirm the stop before reopening")
        if newer["version"] == old["version"]:
            # An agent may refresh checks or the next step, never rewrite the user's order.
            protected = ("goal", "authorized", "owed", "deadline")
            if newer != old or any(self.plan["facts"].get(k) != event["facts"].get(k)
                                   for k in protected):
                raise ValueError("changed instruction requires a newer version")
        if self.plan["run"] and not event["run"]:
            raise ValueError("a refresh cannot discard the linked Attention run")
        # The proposal starts when its step or source changes. Refreshing the
        # same proposal must not turn its first result into pre-existing data.
        if any(previous.get(k) != revised.get(k) for k in ("candidate", "step")):
            origin = revised.get("candidate", {}).get("origin")
            self.candidate_preexisting = any(
                o["origin"] == origin and o["outcome"] != "error" for o in self.observations.values()
            )
        duplicate = self.plan == event
        self.plan, self.stop = event, None
        return duplicate

    def retain_evidence(self) -> None:
        """Keep earlier deciding results and independent checks across plan refreshes."""
        for kind, history in (("finding", self.findings), ("confirmation", self.confirmations)):
            result = self.plan["facts"].get(kind)
            if result is None or (history and history[-1] == result):
                continue
            if history and (instant(result["at"]) <= instant(history[-1]["at"])
                            or any(result["ref"] == row["ref"] for row in history)):
                raise ValueError(f"a replacement {kind} requires fresh evidence")
            history.append(result)

    def observe(self, event: dict) -> bool:
        fields(event, "type scope id origin revision outcome observed_at received_at ref",
               name="observation")
        identity = text(event["id"], "event identity")
        text(event["origin"], "origin")
        text(event["ref"], "observation reference")
        revision(event["revision"])
        choice(event["outcome"], "usable unusable error", "observation outcome")
        if instant(event["observed_at"]) > instant(event["received_at"]):
            raise ValueError("receipt cannot precede observation")
        previous = self.observations.get(identity)
        if previous:
            if any(previous[k] != event[k] for k in ("origin", "revision", "outcome", "observed_at")):
                self.conflicts.append(f"Conflicting observation {identity}")
                return False
            return True
        self.observations[identity] = event
        return False

    def request(self, identity: str, step: str, deliverable: str | None) -> bool:
        action = {"id": identity, "step": step, "deliverable": deliverable,
                  "version": self.current["version"],
                  "revision": self.plan["facts"]["revision"],
                  "taken": None, "not_taken": None, "effect": None}
        previous = self.actions.get(identity)
        if previous:
            if all(previous[k] == action[k] for k in ("step", "deliverable", "revision", "version")):
                return True
            self.conflicts.append(f"Conflicting request {identity}")
            return False
        self.actions[identity] = action
        return False

    def report(self, event: dict) -> bool:
        kind = event["type"]
        fields(event, "type scope id ref at" + (" outcome" if kind == "effect" else ""), name=kind)
        identity = text(event["id"], "action identity")
        text(event["ref"], "action reference")
        when = instant(event["at"])
        action = self.actions.get(identity)
        if action is None:
            raise ValueError("action has no request")
        if kind == "not_taken" and identity.startswith("stop/"):
            raise ValueError("a stop requires observed shutdown")
        if ((kind == "taken" and action["not_taken"]) or
                (kind == "not_taken" and action["taken"])):
            self.conflicts.append(f"Conflicting execution reports for {identity}")
            return False
        if kind == "effect":
            if not action["taken"] or when < instant(action["taken"]["at"]):
                raise ValueError("an effect needs a preceding action")
            terminal = ("stopped" if identity.startswith("stop/") else
                        "delivered" if action["deliverable"] else "completed")
            choice(event["outcome"], f"partial failed {terminal}", "effect")
        previous = action[kind]
        key = (identity, kind, when, event.get("outcome"))
        if previous:
            if key in self.reports:
                if instant(previous["at"]) == when and previous.get("outcome") == event.get("outcome"):
                    action[kind] = event
                return True
            unfinished = previous.get("outcome") == "partial" or (
                identity.startswith("stop/") and previous.get("outcome") == "failed")
            if not unfinished or when <= instant(previous["at"]):
                self.conflicts.append(f"Conflicting {kind} for {identity}")
                return False
        self.reports.add(key)
        action[kind] = event
        return False

    def apply(self, event: dict) -> bool:
        kind = event["type"]
        if kind == "stop":
            fields(event, "type scope instruction")
            order = event["instruction"]
            instruction(order)
            if order["direction"] != "stop":
                raise ValueError("a stop requires a direct stop instruction")
            if order == self.stop:
                return True
            if order["version"] < self.current["version"] or (
                    self.stop and order["version"] == self.current["version"]):
                raise ValueError("old or conflicting stop version")
            self.stop = order
            return self.request(f"stop/{order['version']}", "Stop affected work", None)
        if kind == "observation":
            return self.observe(event)
        if kind == "attempt":
            return self.allowance.add(event)
        if kind == "request":
            fields(event, "type scope id deliverable")
            identity = text(event["id"], "request identity")
            if identity.startswith("stop/"):
                raise ValueError("reserved stop identity")
            deliverable = event["deliverable"]
            if deliverable is not None and deliverable not in self.plan["facts"]["owed"]:
                raise ValueError("the plan does not name this deliverable")
            return self.request(identity, self.plan["facts"]["step"], deliverable)
        if kind in ("taken", "not_taken", "effect"):
            return self.report(event)
        raise ValueError(f"unknown judgment event {kind!r}")

    def snapshot(self, receipt: dict | None) -> dict:
        facts = self.plan["facts"]
        delivered = {a["deliverable"] for a in self.actions.values()
                     if a["version"] == self.plan["instruction"]["version"]
                     and (a["effect"] or {}).get("outcome") == "delivered"}
        context = {
            **facts, "schema": 1, "scope": self.plan["scope"], "receipt": receipt,
            "stop": self.stop is not None, "owed": [d for d in facts["owed"] if d not in delivered],
            "budget": {"limit": self.allowance.limit, "used": len(self.allowance.attempts)},
        }
        if "batch" in facts:
            batch = facts["batch"]
            fields(batch, "rule needed total", name="recorded batch")
            total = number(batch["total"], "total", 1)
            valid = [o for o in self.observations.values()
                     if o["revision"] == facts["revision"] and o["outcome"] != "error"]
            context["batch"] = {"rule": batch["rule"], "needed": batch["needed"],
                                "usable": sum(o["outcome"] == "usable" for o in valid),
                                "remaining": max(0, total - len(valid))}
        return context


def _plan(event: dict, tasks: dict[str, Task], budgets: dict[str, Allowance]) -> bool:
    fields(event, "type scope instruction budget run facts", name="plan")
    scope = event["scope"]
    instruction(event["instruction"])
    if event["instruction"]["direction"] == "stop":
        raise ValueError("record a stop separately")
    fields(event["budget"], "id limit", name="shared budget")
    budget_id = text(event["budget"]["id"], "budget identity")
    limit = number(event["budget"]["limit"], "attempt limit")
    allowance = budgets.setdefault(budget_id, Allowance(limit))
    if allowance.limit != limit:
        raise ValueError("inconsistent shared budget limit")
    if event["run"] is not None:
        text(event["run"], "Attention run")
    facts = event["facts"]
    if not isinstance(facts, dict) or "owed" not in facts or not isinstance(facts["owed"], list):
        raise ValueError("plan facts must include the list of deliverables owed")
    names(facts["owed"], "owed")
    if facts.keys() & {"scope", "schema", "receipt", "budget", "stop", "as_of", "seen_origins"}:
        raise ValueError("reserved fields in plan facts")
    # Validate even a new plan in isolation before it can enter the shared history.
    candidate = Task(event, allowance)
    judge(candidate.snapshot(None))
    if scope in tasks:
        duplicate = tasks[scope].update(event)
    else:
        tasks[scope] = candidate
        duplicate = False
    tasks[scope].retain_evidence()
    return duplicate


def replay(entries: list[dict]) -> tuple[dict[str, Task], bool]:
    """Fold distinct attempts and events. Duplicate arrivals stay in the ledger."""
    tasks, budgets = {}, {}
    duplicate = False
    for entry in entries:
        if entry["kind"] != KIND:
            if entry["kind"].startswith("judgment_"):
                raise ValueError("unsupported judgment record version")
            continue
        event = entry["body"]
        if not isinstance(event, dict):
            raise ValueError("judgment event must be an object")
        scope = text(event.get("scope"), "scope")
        text(event.get("type"), "event type")
        if event.get("type") == "plan":
            duplicate = _plan(event, tasks, budgets)
        else:
            if scope not in tasks:
                raise ValueError(f"missing plan for {scope}")
            duplicate = tasks[scope].apply(event)
        if duplicate:
            tasks[scope].duplicates += 1
        else:
            tasks[scope].last_change_seq = entry["seq"]
            if event["type"] == "attempt":
                tasks[scope].allowance.last_change_seq = entry["seq"]
    return tasks, duplicate


def view(task: Task, entries: list[dict], head: str, now: datetime,
         latest: dict | None) -> dict:
    """Rebuild a brief from authoritative inputs, including fresh dispatch checks."""
    plan = task.plan
    receipt, checks = None, []
    if plan["run"]:
        receipt = asdict(stale.checkpoint(entries, plan["run"], stale.DISPATCH, head))
        # Attention exposes tuples in Python and arrays on the wire.
        for key in ("flags", "results", "unlinked"):
            receipt[key] = list(receipt[key])
        linked = {r["example"] for r in receipt["results"]}
        checks = [row["body"] for row in entries if row["kind"] == stale.EXAMPLE_RERUN
                  and row["body"]["example"] in linked]
    context = task.snapshot(receipt)
    actions = list(task.actions.values())
    observations = list(task.observations.values())
    attempts = list(task.allowance.attempts.values())
    current = sorted((o for o in observations if o["revision"] == head),
                     key=lambda item: instant(item["observed_at"]))
    # Provenance spans revisions. Current checks and batch counts above still
    # use only the relevant revision. Never count an error as another source.
    measured = [o for o in observations if o["outcome"] != "error"]
    arrival = None
    if "candidate" in context and not task.candidate_preexisting:
        origin = context["candidate"]["origin"]
        if any(o["origin"] != origin for o in measured):
            arrival = next((o["id"] for o in measured if o["origin"] == origin), None)
    pending = []
    current_stop = f"stop/{task.stop['version']}" if task.stop else None
    for action in actions:
        outcome = (action["effect"] or {}).get("outcome")
        # Repeated stop instructions cover one shutdown. The latest requires
        # exit evidence. Older requests and failures remain in the action history.
        is_stop = action["id"].startswith("stop/")
        if action["not_taken"] or (is_stop and action["id"] != current_stop):
            continue
        if outcome in (None, "partial") or (is_stop and outcome == "failed"):
            pending.append(action["id"])
    pending += [a["id"] for a in attempts if a["scope"] == plan["scope"] and a["outcome"] == "started"]
    outcomes = [(a["effect"] or {}).get("outcome") for a in actions
                if a["step"] == context["step"] and a["revision"] == head
                and a["version"] == plan["instruction"]["version"]]
    conflicts = task.conflicts + task.allowance.conflicts
    prior = context.get("commitment", {}).get("prior_attempts", [])
    if len(prior) + len(task.findings) > len(attempts):
        conflicts.append("Missing attempts for recorded results or prior variants")
    if "batch" in plan["facts"]:
        if sum(o["outcome"] != "error" for o in current) > plan["facts"]["batch"]["total"]:
            conflicts.append("More distinct observations than registered opportunities")
    progress = Progress(
        now=now, head=head, pending=tuple(pending),
        completed=any(outcome in ("delivered", "completed") for outcome in outcomes),
        failed_action=bool(outcomes and outcomes[-1] == "failed"),
        conflicts=tuple(conflicts), shutdown_confirmed=task.exited,
        instruction_mismatch=latest is not None and latest != task.current,
        origins=tuple(o["origin"] for o in measured),
        candidate_observation=arrival,
        measurement_error=bool(current and current[-1]["outcome"] == "error"),
    )
    result = judge(context, progress=progress)
    for item in task.findings + task.confirmations:
        if item["outcome"] != "pass":
            result["warnings"].append(f"Recorded {item['outcome']} at {item['ref']}.")
    for item in checks:
        if item["outcome"] != stale.PASSED:
            result["warnings"].append(f"Recorded {item['example']} {item['outcome']} at {item['commit']}.")
    for item in observations:
        if item["outcome"] == "error":
            result["warnings"].append(f"Failed measurement {item['id']} at {item['ref']}.")
    return {
        **result, "seq": len(entries), "head": head, "instruction": task.current,
        "last_change_seq": max(task.last_change_seq, task.allowance.last_change_seq),
        "as_of": now.isoformat(), "latest_observation": current[-1] if current else None,
        "instruction_checked": latest == task.current, "receipt": receipt, "checks": checks,
        "budget": plan["budget"], "attempts": attempts, "pending": pending, "actions": actions,
        "shutdown_confirmed": task.exited, "observations": observations,
        "duplicates": task.duplicates, "conflicts": conflicts,
        "findings": task.findings, "confirmations": task.confirmations,
    }
