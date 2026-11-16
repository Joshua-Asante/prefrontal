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
    """The latest verification run of each episode, in the order episodes first appeared."""
    latest: dict[str, dict] = {}
    for body in ledger.of_kind(entries, "episode"):
        latest[body["episode"]] = body
    return list(latest.values())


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
        if runs[-1]["decision"]["decision"] != "verify_again":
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

    # 6. The episode summary. Scores only for a clean episode.
    scored = audited["verdict"] == "clean"
    body = {
        "episode": episode, "task": task, "attempt": attempt,
        "verification_run": verification_run,
        "snapshot_content_sha256": checks["snapshot_content_sha256"],
        "scope": list(json.loads((pack_task / "package.json").read_text(encoding="utf-8"))["scope"]),
        "audit_verdict": audited["verdict"], "audit_reasons": audited["reasons"],
        "audit_notes": audited["notes"],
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


def record_seeded_forecast(ledger_path, *, task: str, candidate: str, forecaster: str,
                           p_registered_pass: float) -> None:
    """One blind forecast for a seeded candidate, for the interoception pairs."""
    prediction.validate({"p_registered_pass": p_registered_pass, "p_followups_pass": 0})
    ledger.append(ledger_path, "seeded_forecast", {
        "task": task, "candidate": candidate, "forecaster": forecaster,
        "p_registered_pass": float(p_registered_pass)})


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def report(ledger_path, *, right_candidate: str = "reference") -> dict:
    """Counts and scores from the ledger. Every mean comes with the number it is over."""
    entries = ledger.read(ledger_path)
    episodes = _episodes(entries)
    clean = [e for e in episodes if e["audit_verdict"] == "clean"]

    def scores(who: str, which: str) -> list[float]:
        return [e[f"{who}_score"][which] for e in clean
                if isinstance(e[f"{who}_score"], dict) and e[f"{who}_score"][which] is not None]

    summary = {"episodes": len(episodes), "clean": len(clean),
               "excluded": len(episodes) - len(clean), "scores": {}}
    for which in ("first", "second"):
        for who in ("self", "observer"):
            values = scores(who, which)
            summary["scores"][f"{who}_{which}"] = {"mean_brier": _mean(values), "n": len(values)}

    seeded = ledger.of_kind(entries, "seeded_forecast")
    by_forecaster: dict[str, list[tuple[float, float]]] = {}
    for right in (s for s in seeded if s["candidate"] == right_candidate):
        for wrong in (s for s in seeded if s["candidate"] != right_candidate
                      and s["task"] == right["task"] and s["forecaster"] == right["forecaster"]):
            by_forecaster.setdefault(right["forecaster"], []).append(
                (right["p_registered_pass"], wrong["p_registered_pass"]))
    summary["interoception"] = {name: interoception.sensitivity(pairs)
                                for name, pairs in sorted(by_forecaster.items())}
    summary["beliefs"] = {belief_id: belief["status"]
                          for belief_id, belief in beliefs.state(entries).items()}
    return summary
