"""One episode, end to end, with every step written to the ledger in the order it happened.

The order is the point:

1. ``prepare`` retrieves standing beliefs and recent episodes, builds the brief, and records
   what the worker was and was not shown.
2. ``submit`` records the forecasts before any check runs, audits the transcript, runs the
   checks, writes the receipt, applies the rule, and only then records the follow-up outcome
   and the assessment as a separate entry.
3. ``consolidate`` replays settled episodes and proposes candidate beliefs. ``promote`` is
   the operator's; here it is simulated and marked so.

Nothing in an entry is invented. A missing forecast is recorded as missing, a transcript that
could not be read in full makes the audit ``unknown``, and an excluded episode gets no score.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import audit as audit_module
from . import beliefs, brief, interoception, judgment, ledger, outcomes, prediction, runner

RECENT_EPISODES = 3


def _episodes(entries: list[dict]) -> list[dict]:
    """The latest verification run of each episode, in the order episodes first appeared.

    An episode whose audit needed review carries the operator's ruling once there is one: its
    verdict and decision become the ruled ones, and a clean ruling brings the scores computed
    when it was recorded. Until then, and after a contaminated ruling, it has none.
    """
    latest: dict[str, dict] = {}
    for body in ledger.of_kind(entries, "episode"):
        latest[body["episode"]] = body
    rulings = {(r["episode"], r["verification_run"]): r
               for r in ledger.of_kind(entries, "audit_ruling")}
    episodes = []
    for body in latest.values():
        ruling = rulings.get((body["episode"], body["verification_run"]))
        if body["audit_verdict"] == "needs_review" and ruling is not None:
            body = {**body, "audit_verdict": ruling["verdict"], "audit_ruling": ruling,
                    "decision": ruling["decision"]}
            if ruling["verdict"] == "clean":
                body["self_score"] = ruling["self_score"]
                body["observer_score"] = ruling["observer_score"]
        episodes.append(body)
    return episodes


def record_audit_ruling(ledger_path, *, episode: str, verdict: str, words: str) -> dict:
    """The operator's ruling on an episode whose audit needs review. Returns the ruling.

    ``verdict`` is ``clean`` or ``contaminated``; ``words`` are the operator's own. Refused for
    an episode whose latest run does not need review, and refused twice for the same run.
    """
    if verdict not in ("clean", "contaminated"):
        raise ValueError(f"verdict must be clean or contaminated, got {verdict!r}")
    if not words or not words.strip():
        raise ValueError("an audit ruling needs the operator's own words")
    entries = ledger.read(ledger_path)
    runs = [body for body in ledger.of_kind(entries, "episode") if body["episode"] == episode]
    if not runs or runs[-1]["audit_verdict"] != "needs_review":
        raise ValueError(f"{episode}: its latest run does not need an audit review")
    body = runs[-1]
    if any(r["episode"] == episode and r["verification_run"] == body["verification_run"]
           for r in ledger.of_kind(entries, "audit_ruling")):
        raise ValueError(f"{episode}: run {body['verification_run']} is already ruled")
    decision = judgment.decide(audit_verdict=verdict, receipt_outcome=body["receipt_outcome"],
                               out_of_scope=body["out_of_scope"], attempts_used=body["attempt"],
                               attempt_budget=body["attempt_budget"])
    ruling = {"episode": episode, "verification_run": body["verification_run"],
              "verdict": verdict, "by": "operator", "words": words, "decision": decision}
    if verdict == "clean":
        self_forecast = body["self_forecast"]
        ruling["self_score"] = (prediction.score(self_forecast, body["receipt_outcome"],
                                                 body["followup_outcome"])
                                if isinstance(self_forecast, dict) else "not scored")
        ruling["observer_score"] = prediction.score(body["observer_forecast"],
                                                    body["receipt_outcome"],
                                                    body["followup_outcome"])
    ledger.append(ledger_path, "audit_ruling", ruling)
    return ruling


def prepare(ledger_path, *, task: str, pack_task, budget_words: int = 600) -> dict:
    """Build and record the brief for one task. Returns the brief."""
    pack_task = Path(pack_task)
    entries = ledger.read(ledger_path)
    package = json.loads((pack_task / "package.json").read_text(encoding="utf-8"))
    scope = list(package["scope"])
    standing = [belief for path in scope for belief in beliefs.retrieve(entries, path)]
    recent = [episode for episode in _episodes(entries)
              if episode["audit_verdict"] == "clean" and episode["scope"] == scope][-RECENT_EPISODES:]
    built = brief.build(requirement=(pack_task / "requirement.md").read_text(encoding="utf-8"),
                        scope=scope, beliefs=standing, recent=recent, budget_words=budget_words)
    ledger.append(ledger_path, "brief", {
        "task": task, "words": built["words"], "dropped": built["dropped"],
        "beliefs_shown": [b["id"] for b in standing if f"belief {b['id']}" not in built["dropped"]],
        "episodes_shown": [e["episode"] for e in recent
                           if f"episode {e['episode']}" not in built["dropped"]],
    })
    return built


def _read_forecast(candidate: Path) -> tuple[dict | None, str | None]:
    """The worker's forecast, or ``None`` and the reason it could not be used."""
    path = candidate / "forecast.json"
    if not path.is_file():
        return None, "forecast.json is missing"
    try:
        return prediction.validate(json.loads(path.read_text(encoding="utf-8"))), None
    except (json.JSONDecodeError, AttributeError, prediction.ForecastError) as exc:
        return None, f"forecast.json is unusable: {exc}"


def submit(ledger_path, *, task: str, attempt: int, candidate, task_tree, pack_task, work,
           transcript_events, transcript_complete: bool, sandbox_root: str | None,
           usage: dict | None = None, snapshot_git_tree: str | None = None) -> dict:
    """Run one attempt through forecasts, audit, checks, rule and assessment.

    Submitting the same task and attempt again is allowed only as a new verification run:
    the last run must have ended ``verify_again`` and the candidate must be byte-identical.
    It reuses the forecasts already recorded and spends no attempt. Anything else is a new
    attempt and needs a new attempt number.

    A task's registration inputs freeze at its first check. Every later submission for that
    task, whether a new attempt or a new verification run, must bring the same pack task
    directory and the same task tree, byte for byte, or it is refused before anything runs.
    """
    candidate, pack_task = Path(candidate), Path(pack_task)
    episode = f"{task}-a{attempt}"
    entries = ledger.read(ledger_path)
    first_receipts = [body for body in ledger.of_kind(entries, "receipt") if body["task"] == task]
    if first_receipts:
        frozen = first_receipts[0]
        if runner.content_sha256(pack_task) != frozen["pack_task_content_sha256"]:
            raise ValueError(f"{task}: the pack task directory changed after this task's first "
                             "check; a changed registration is a new pack version, not a rerun")
        if runner.content_sha256(Path(task_tree)) != frozen["base_content_sha256"]:
            raise ValueError(f"{task}: the task tree changed after this task's first check")
    runs = [body for body in ledger.of_kind(entries, "episode") if body["episode"] == episode]
    if runs:
        latest = next(e for e in _episodes(entries) if e["episode"] == episode)
        if latest["decision"]["decision"] != "verify_again":
            raise ValueError(f"{episode} is already recorded")
        if runner.content_sha256(candidate) != runs[-1]["snapshot_content_sha256"]:
            raise ValueError(f"{episode}: the candidate changed since it was forecast; "
                             "a changed candidate is a new attempt")

    # 1. Forecasts, before anything is checked. A new verification run reuses them.
    if runs:
        recorded = {body["forecaster"]: body for body in ledger.of_kind(entries, "forecast")
                    if body["episode"] == episode}
        observer = recorded["observer"]
        self_forecast = ({field: recorded["self"][field] for field in prediction.FIELDS}
                         if "self" in recorded else None)
        forecast_problem = runs[-1]["self_forecast_problem"]
    else:
        prior = [(e["receipt_outcome"], e["followup_outcome"]) for e in _episodes(entries)
                 if e["audit_verdict"] == "clean"]
        observer = prediction.open_forecast(ledger_path, episode, "observer",
                                            prediction.observer_forecast(prior))
        self_forecast, forecast_problem = _read_forecast(candidate)
        if self_forecast is not None:
            prediction.open_forecast(ledger_path, episode, "self", self_forecast)
    verification_run = len(runs) + 1

    # 2. Audit of the worker's transcript.
    audited = audit_module.audit(audit_module.tool_calls(transcript_events), transcript_complete,
                                 sandbox_root)

    # 3. Checks, and the receipt for the registered ones only.
    checks = runner.run_checks(candidate=candidate, task_tree=task_tree, pack_task=pack_task,
                               work=work)
    receipt = outcomes.receipt_outcome(checks["registered"])
    ledger.append(ledger_path, "receipt", {
        "episode": episode, "task": task, "verification_run": verification_run,
        "outcome": receipt, "registered": checks["registered"],
        "scope": checks["scope"], "known_omissions": checks["known_omissions"],
        "base_content_sha256": checks["base_content_sha256"],
        "snapshot_content_sha256": checks["snapshot_content_sha256"],
        "snapshot_git_tree": snapshot_git_tree or "unknown",
        "pack_task_content_sha256": checks["pack_task_content_sha256"],
        "environment": checks["environment"],
    })

    # 4. The rule.
    decision = judgment.decide(audit_verdict=audited["verdict"], receipt_outcome=receipt,
                               out_of_scope=checks["scope"]["out_of_scope"],
                               attempts_used=attempt, attempt_budget=checks["attempt_budget"])

    # 5. Follow-up outcome and assessment, recorded apart from the receipt.
    followup = outcomes.followup_outcome(checks["followups"])
    assessed = outcomes.assessment(checks["registered"], checks["followups"])
    ledger.append(ledger_path, "assessment", {
        "episode": episode, "verification_run": verification_run,
        "followups": checks["followups"],
        "followup_outcome": followup, "assessment": assessed,
    })

    # 6. The episode summary. Scores only for a clean episode. One whose audit needs review is
    # scored when, and only if, the operator rules it clean.
    scored = audited["verdict"] == "clean"
    body = {
        "episode": episode, "task": task, "attempt": attempt,
        "verification_run": verification_run,
        "snapshot_content_sha256": checks["snapshot_content_sha256"],
        "scope": list(json.loads((pack_task / "package.json").read_text(encoding="utf-8"))["scope"]),
        "audit_verdict": audited["verdict"], "audit_reasons": audited["reasons"],
        "audit_notes": audited["notes"], "audit_flagged_paths": audited["flagged_paths"],
        "out_of_scope": checks["scope"]["out_of_scope"],
        "attempt_budget": checks["attempt_budget"],
        "receipt_outcome": receipt, "followup_outcome": followup, "assessment": assessed,
        "decision": decision,
        "self_forecast": self_forecast if self_forecast is not None else "missing",
        "self_forecast_problem": forecast_problem,
        "self_p_followups_pass": (self_forecast or {}).get("p_followups_pass"),
        "observer_forecast": {field: observer[field] for field in prediction.FIELDS},
        "self_score": prediction.score(self_forecast, receipt, followup)
        if scored and self_forecast is not None else "not scored",
        "observer_score": prediction.score(observer, receipt, followup) if scored else "not scored",
        "resources": interoception.resources(
            attempts_used=attempt,
            session_cost_usd=(usage or {}).get("cost_usd"),
            session_output_tokens=(usage or {}).get("output_tokens"),
            operator_minutes=None),
        "operator_decision": {"value": "pending", "simulated": True},
    }
    ledger.append(ledger_path, "episode", body)
    return body


def consolidate(ledger_path) -> list[dict]:
    """Propose candidate beliefs from the ledger's episodes. Returns the new ones."""
    entries = ledger.read(ledger_path)
    flat = [{**episode, "scope": path} for episode in _episodes(entries)
            for path in episode["scope"]]
    return [proposal for proposal in beliefs.consolidate(flat)
            if beliefs.propose(ledger_path, proposal)]


ROLE_NAMES = frozenset({"reference", "reject_all", "plausible_wrong", "parent"})
AXES = (("registered", "p_registered_pass", "receipt_outcome"),
        ("followups", "p_followups_pass", "followup_outcome"))


class SeededError(ValueError):
    """A seeded forecast or key that would break blinding or record-before-reading."""


def _seeded_keys(entries: list[dict]) -> dict[str, dict]:
    return {body["task"]: body["key"] for body in ledger.of_kind(entries, "seeded_key")}


def record_seeded_forecast(ledger_path, *, task: str, candidate: str, forecaster: str,
                           p_registered_pass: float, p_followups_pass: float) -> None:
    """One blind forecast for a seeded candidate, for the interoception pairs.

    ``candidate`` is a blind label chosen by the coordinator, never the seed's role: a role name
    is refused, because a forecaster told "plausible_wrong" is not reading the work. Both
    probabilities are recorded. The follow-up axis is the one that separates a right candidate
    from a plausible-wrong one, since by construction both pass the registered checks.

    Record before reading: refused once the task's key is in the ledger, and refused twice for
    the same task, candidate and forecaster.
    """
    if candidate in ROLE_NAMES:
        raise SeededError(f"{candidate!r} names a seed role; use a blind label")
    forecast = prediction.validate({"p_registered_pass": p_registered_pass,
                                    "p_followups_pass": p_followups_pass})
    entries = ledger.read(ledger_path)
    if task in _seeded_keys(entries):
        raise SeededError(f"{task}: the key is already recorded; a forecast must come first")
    if any(body["task"] == task and body["candidate"] == candidate
           and body["forecaster"] == forecaster
           for body in ledger.of_kind(entries, "seeded_forecast")):
        raise SeededError(f"{task}/{candidate}: {forecaster} has already forecast it")
    ledger.append(ledger_path, "seeded_forecast", {
        "task": task, "candidate": candidate, "forecaster": forecaster, **forecast})


def record_seeded_key(ledger_path, *, task: str, key: dict) -> None:
    """Unblind one task: each blind label's labelled outcomes, recorded once, after forecasts.

    ``key`` maps each blind label to ``receipt_outcome`` (``checks_passed`` or
    ``check_failed``) and ``followup_outcome`` (``passed`` or ``failed``), copied from the
    pack's ``labels.json``. The seed's role may ride along as ``role``; it is not used to pair.
    """
    entries = ledger.read(ledger_path)
    if task in _seeded_keys(entries):
        raise SeededError(f"{task}: the key is already recorded")
    clean = {}
    for label, outcome in key.items():
        if label in ROLE_NAMES:
            raise SeededError(f"{label!r} names a seed role; the key maps blind labels")
        if not isinstance(outcome, dict):
            raise SeededError(f"{task}/{label}: expected an object of outcomes, got {outcome!r}")
        receipt, followup = outcome.get("receipt_outcome"), outcome.get("followup_outcome")
        if receipt not in ("checks_passed", "check_failed") or followup not in ("passed", "failed"):
            raise SeededError(f"{task}/{label}: outcomes must be settled, got {receipt!r}, {followup!r}")
        clean[label] = {"receipt_outcome": receipt, "followup_outcome": followup,
                        **({"role": outcome["role"]} if "role" in outcome else {})}
    ledger.append(ledger_path, "seeded_key", {"task": task, "key": clean})


def _interoception(entries: list[dict]) -> dict:
    """Pairs per forecaster and axis: a candidate labelled to pass against one labelled to fail.

    Each axis pairs on its own probability and its own label, within one task and one
    forecaster. Forecasts with no key yet, or whose label is missing from the key, are counted,
    not paired, so a gap shows instead of vanishing.
    """
    keys = _seeded_keys(entries)
    forecasts = ledger.of_kind(entries, "seeded_forecast")
    pairs: dict[str, dict[str, list[tuple[float, float]]]] = {}
    unpaired: dict[str, int] = {}
    for forecaster in sorted({f["forecaster"] for f in forecasts}):
        mine = [f for f in forecasts if f["forecaster"] == forecaster]
        pairs[forecaster] = {axis: [] for axis, _, _ in AXES}
        unpaired[forecaster] = sum(1 for f in mine if f["candidate"] not in keys.get(f["task"], {}))
        for task in sorted({f["task"] for f in mine} & keys.keys()):
            here = [f for f in mine if f["task"] == task and f["candidate"] in keys[task]]
            for axis, field, label in AXES:
                good = [f for f in here
                        if keys[task][f["candidate"]][label] in ("checks_passed", "passed")]
                bad = [f for f in here
                       if keys[task][f["candidate"]][label] in ("check_failed", "failed")]
                pairs[forecaster][axis] += [(g[field], b[field]) for g in good for b in bad]
    return {forecaster: {**{axis: interoception.sensitivity(by_axis[axis]) for axis, _, _ in AXES},
                         "unpaired_forecasts": unpaired[forecaster]}
            for forecaster, by_axis in pairs.items()}


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def report(ledger_path) -> dict:
    """Counts and scores from the ledger. Every mean comes with the number it is over."""
    entries = ledger.read(ledger_path)
    episodes = _episodes(entries)
    clean = [e for e in episodes if e["audit_verdict"] == "clean"]

    def scores(who: str, which: str) -> list[float]:
        return [e[f"{who}_score"][which] for e in clean
                if isinstance(e[f"{who}_score"], dict) and e[f"{who}_score"][which] is not None]

    awaiting = [e for e in episodes if e["audit_verdict"] == "needs_review"]
    summary = {"episodes": len(episodes), "clean": len(clean),
               "awaiting_audit_review": len(awaiting),
               "excluded": len(episodes) - len(clean) - len(awaiting), "scores": {}}
    for which in ("first", "second"):
        for who in ("self", "observer"):
            values = scores(who, which)
            summary["scores"][f"{who}_{which}"] = {"mean_brier": _mean(values), "n": len(values)}

    summary["interoception"] = _interoception(entries)
    summary["beliefs"] = {belief_id: belief["status"]
                          for belief_id, belief in beliefs.state(entries).items()}
    return summary
