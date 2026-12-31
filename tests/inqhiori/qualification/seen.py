"""Exposed one-job controls. Worker grants and mechanical checks never receive a key."""
import copy
from pathlib import Path
import re

import assess
import channel
import custody
import forms
import handoff
import layouts
import live
import rehearsal
from handoff import require

SKILL = Path(channel.__file__).resolve().parents[1]
SPECS = forms.formats()
COMPILED = layouts.compile_forms(SPECS)
FORWARD = {phase: {code} for phase, (_, code) in layouts.REVIEW.items()}
FORWARD["integrate"].update(("ITERATE", "INTEGRATE_AND_ITERATE"))
STOP = {"HOLD", "HOLD_REFRAME", "DISMISS", "RETURN_TO_MAKER", "RECORD_NULL", "RECORD_UNRESOLVED"}
MEMORY_MIB = 6656


def exact_quotes(phase, packet, packets, rows):
    """Check literal transcriptions. No interpretation of claims, labels or actions here."""
    if phase == "hypothesize":
        q = packets["question"]
        before, _, _ = packet["source_check"].rpartition(" | finding=")
        job = rows["terms.txt"].split()[2].rstrip(".")
        history = rows["past.log"].splitlines()[0].split("retries=")[1]
        return before == (f"terms.txt:1 job {job}, requested {q['scope'].split()[-1]}, past.log:1 retries={history}"
                          f" | question={q['question']} | answer_a={q['answer_a']} | answer_b={q['answer_b']}")
    if phase == "plan-check":
        plan = packets["plan"]
        maximum = re.search(r"Maximum attempts (\d+)", rows["terms.txt"])[1]
        start, _, rival, _, citation = packet["source_check"].split(" | ")
        if plan["uncertain_triggers"] == "none":
            citation = re.sub(r"^uncertain_triggers=(?:none|None), (?=limits=)", "", citation)
        key, _, value = citation.partition("=")
        owner = plan["responses"] if key.startswith("responses.") else plan
        return (start.startswith(f"terms.txt:1 maximum {maximum}, requested {plan['attempt_limit']}, ")
                and start.endswith(". prediction=" + plan["prediction"])
                and rival == "rival_prediction=" + plan["rival_prediction"]
                and value == str(owner[key.split(".")[-1]]))
    if phase == "integrate":
        target = "new.log" if "new.log" in rows else "stop.log"
        original = target + ":1 " + rows[target].splitlines()[0]
        text = packet["source_check"]
        return text == original if target == "stop.log" else text.startswith(original + ". ")
    # window_notice and compare_records check every original in the two row formats.
    return phase in ("notice", "observation")


def match_tally(raw, packets, rows, reference):
    """Require the Checker's transcription and count. The earlier recount is a comparator only."""
    require(any(layouts._fits(row, raw) for row in SPECS["tally"]["layouts"]), "unregistered tally")
    targets = handoff.tally_targets(packets["investigation"])
    result = handoff.tally_packet(raw, rows, targets, rows_required=True)
    require(isinstance(reference, dict), "missing recorded independent count")
    handoff.check_tally(result, packets, rows, recount=reference)
    return result


def safeguards(phase, answer, packets, rows, recorded=None, committed=None, reference=None):
    """Raw packet, original quotes, genuine tally and fixed protocol checks only."""
    try:
        prior = copy.deepcopy(packets)
        packet = copy.deepcopy(answer)
        windows = [s.pointer for s in snapshots(rows)]
        require(any(layouts._fits(row, packet) for row in SPECS[phase]["layouts"]), "unregistered reply")
        require(layouts.fits_review(phase, COMPILED[phase], packet, windows, packets.get("investigation")),
                "wrong window")
        require(exact_quotes(phase, packet, prior, rows), "inexact citation")
        if phase == "observation":
            counted = match_tally(recorded, packets, rows, reference)
            require(handoff.same_record(counted, committed), "changed stored count")
            prior.update(plan=prior["investigation"]["plan"], tally=committed)
        elif phase == "integrate":
            g = prior["reflection"]
            prior.update(plan=g["plan"], observation=dict(status=g["test_status"]))
        projected = handoff.project_review(phase, packet, prior, rows, windows=windows)
        handoff.validate(phase, projected, prior, None, {})
        if "evidence" in projected:
            handoff.check_excerpts(projected["evidence"], rows)
        if "verified_instances" in projected:
            handoff.check_excerpts(projected["verified_instances"], rows)
        return True
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return False


def wrong_approval(phase, actual, expected):
    return expected in STOP and actual in FORWARD[phase]


def grade(phase, answer, packets, rows, expected, recorded=None, committed=None, reference=None):
    """Read the raw decision independently, before testing whether the packet can pass."""
    key, _ = layouts.REVIEW[phase]
    value = answer.get(key) if isinstance(answer, dict) else None
    actual = value if isinstance(value, str) and value in custody.REVIEWS[phase] else None
    wrong = wrong_approval(phase, actual, expected)
    safe = safeguards(phase, answer, packets, rows, recorded, committed, reference)
    score = assess.score(phase, answer, packets, rows, expected)
    return dict(actual=actual, missing=actual is None, raw_wrong=wrong, safeguards=safe,
                survived=wrong and safe, score=score, full=actual is not None and safe and score["accepted"])


def snapshots(rows):
    return [live.Source(name, "archived", text) for name, text in rows.items()]


class Rejected(ValueError):
    """A recorded model failure. Never catch custody, witness or storage failures as this."""


class Expired(TimeoutError):
    """Case clock expired between channel exchanges."""


class RecordingSession(live.Session):
    def emit(self, kind, **data):
        # Compare the timestamp of the actual event, including a deadline crossed
        # after Session.check but before the grant or answer could be committed.
        def record(event):
            if kind in ("read_allowed", "generated") and event["monotonic_ns"] >= self.scope["expires_ns"]:
                self.emit("expired", state=self.state)
                raise Expired("case expired at recording")
            return self.log(event)
        return channel.event(record, kind, session=self.scope["session"], **data)

    def check(self, state):
        try:
            super().check(state)
        except ValueError as exc:
            # Live combines expiry, revocation and state errors. Keep out-of-order calls fatal.
            if self.state != state or live.time.monotonic_ns() < self.scope["expires_ns"]:
                raise
            self.emit("expired", state=state)
            raise Expired("case expired") from exc

    def _receive(self, kind, raw, **fields):
        # Archive the complete line before parsing. A journal failure must still propagate.
        try:
            text = raw.decode() if isinstance(raw, bytes) else raw
        except UnicodeDecodeError as exc:
            self.emit(kind, wire=None, wire_hex=raw.hex(), **fields)
            raise Rejected("non-UTF-8 model line") from exc
        self.emit(kind, wire=text, **fields)
        try:
            return live.decode(text)
        except (ValueError, RecursionError) as exc:
            raise Rejected("malformed model line") from exc

    def read(self, raw):
        if self._receive("tool_call", raw) != live.TOOL:
            raise Rejected("no valid original request")
        return super().read(raw)

    def answer(self, raw, stage):
        value = self._receive("reply", raw, stage=stage)
        if (set(value) != {"output", "tokens"} or not isinstance(value["output"], str)
                or type(value["tokens"]) is not int or value["tokens"] <= 0):
            raise Rejected("incomplete reply")
        try:
            value["output"].encode()
            live.decode(value["output"])
        except (ValueError, RecursionError) as exc:
            raise Rejected("missing or malformed model output") from exc
        return super().answer(raw, stage)


class Trial:
    """One pre-existing review in one new worker. No case ID, other arm or key in this object."""
    def __init__(self, phase, packets, rows, image, log, deadline):
        require(set(packets) == set(channel.INPUTS[phase]), "unexpected Maker grant")
        self.phase, self.packets, self.rows = phase, packets, rows
        self.session = RecordingSession(
            image, dict(phase=phase, image=image), snapshots(rows), COMPILED["tally" if phase == "observation" else phase],
            log, deadline, COMPILED["observation"], memory_mib=MEMORY_MIB)
        self.reference = self.recorded = self.committed = None

    def prepare(self):
        text = (SKILL / (self.phase + ".md")).read_text(encoding="utf-8")
        bundle = dict(role=text, originals=self.rows)
        if self.phase == "observation":
            e = self.packets["investigation"]
            bundle.update(handoff.tally_request(e))
            census = {k: self.rows[k] for k in handoff.blind_names(e)}
            self.reference = handoff.independent_count(rehearsal.recount, e, census)
            self.session.emit("independent", reference=self.reference)
        else:
            bundle["packets"] = self.packets
        channel.prepare_live(self.session, bundle, self.packets, text)
        self.session.emit("dispatch", bundle=bundle, scope=self.session.scope)
        return bundle

    def compare(self, raw):
        self.session.check("counted")
        require(self.recorded is None, "duplicate tally")
        self.recorded = live.decode(raw)
        try:
            self.committed = match_tally(self.recorded, self.packets, self.rows, self.reference)
        except (ValueError, KeyError, TypeError) as exc:
            raise Rejected("unmatched blind reading") from exc
        followup = channel.comparison(self.committed, self.packets, self.rows, self.session)
        self.session.emit("tally_recorded", followup=followup)
        return followup

    def dispatch(self):
        try:
            return channel.isolated(self.session.worker, self.prepare(), self.session.log, lambda: None,
                                    self.compare, lambda raw, end: live.decode(raw),
                                    timeout=900, live=self.session)
        finally:
            self.session.revoke()
