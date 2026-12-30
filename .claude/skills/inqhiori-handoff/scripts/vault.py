"""Separate Linux archive and approval service for one live inquiry.

A trusted launcher pins four different service principals. Only the archive
owns the cross-case registry. Neither service offers an evidence read API.
"""
import json
import math
import os
import re
import time

from custody import (Journal, Link, REVIEWS, _peer, _receive, _send, _sync, check_forwarded_tally,
                     check_tally_request, reconcile)
from handoff import require, scope, same_record as _same, tally_shape, tally_packet, unique_keys
from layouts import fits_review


def _private(root):
    info = root.stat()
    require(root.is_dir() and not root.is_symlink() and info.st_uid == os.getuid()
            and not info.st_mode & 0o077, "need private service storage")


def _create(path):
    path.mkdir(mode=0o700)
    _sync(path.parent)


def _key(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,119}", value),
            "expected a stable opaque identifier")
    return value.lower()


def _register(root, policy):
    """A reservation excludes prior discovery and all past reservations.

    Keep opaque identifiers after raw records expire. Never recycle them.
    """
    import fcntl
    _private(root)
    case = _key(policy["case"])
    require(policy["history"]["case_id"] == policy["case"], "different history")
    require(isinstance(policy["purpose"], str) and policy["purpose"].strip()
            and time.time() < policy["deadline"] < policy["dispose_at"]
            and math.isfinite(policy["dispose_at"]), "scope or retention unavailable")
    window = policy["manifest"]["reserved"]
    reserved = _key(policy["identities"][window[0]]) if window else None
    sources = [_key(v) for v in policy["identities"].values()]
    require(len(set(sources)) == len(sources), "duplicate source identity")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        for name in ("cases", "claims"):
            if not (root / name).exists():
                _create(root / name)
        claims = root / "claims"
        directory = root / "cases" / case
        _create(directory)
        _create(claims / ("approval-" + _key(policy["approval"])))
        for name in sources:
            slot = claims / ("source-" + name)
            if slot.exists():
                require(name != reserved and (slot / "seen").is_dir(), "source previously used")
            else:
                _create(slot)
                _create(slot / ("reserved" if name == reserved else "seen"))
        return directory, claims / ("source-" + reserved) if reserved else None
    finally:
        os.close(fd)


def _check_decision(policy, docs, decision, supervisor):
    auth = decision["authorization"]
    suffix = "2" if "plan2.json" in docs else ""
    plan = docs[f"plan{suffix}.json"]
    review = docs[f"plan-check{suffix}.json"]
    if suffix:
        require(docs["plan-check.json"]["review"] == "HOLD", "invalid revision")
    expected = scope(policy["history"], plan, 2 if suffix else 1, review["recorded_at"])
    require(_same(decision, dict(authorization=docs["authorization.json"], plan=plan, review=review))
            and auth["supervisor"] == f"uid-{supervisor['uid']}-pid-{supervisor['pid']}"
            and review["review"] == "CLEAR" and plan["review_requested"] is True
            and auth["permission"] in ("RELEASE", "WITHHOLD")
            and all(auth[k] == v for k, v in expected.items())
            and auth["results_pointer"] == policy["manifest"]["reserved"][0], "wrong release scope")


def _serve(sock, expected, process):
    with sock, sock.makefile("rb") as stream:
        peer = _peer(sock, expected)
        n = 0
        while True:
            request = _receive(stream)
            n += 1
            require(request["n"] == n, "unexpected sequence")
            kind = request["kind"]
            reply = process(peer, kind, request["data"])
            _send(sock, dict(n=n, result=reply))
            if kind == "finish":
                return


def authority(sock, expected, root, approve):
    """Run under the approver's UID. Supply a separately administered decision provider."""
    _private(root)
    log = Journal(root / "decisions")
    admitted = None
    used = False

    def decide(peer, action, request):
        nonlocal admitted, used
        if action == "finish":
            log.append("finished")
            return
        require(action in ("admit", "release") and not used, "unexpected decision")
        policy = request["policy"]
        if action == "admit":
            require(admitted is None, "duplicate admission")
            admitted = policy
        else:
            require(_same(policy, admitted) and request["decision"]["authorization"]["permission"] == "RELEASE",
                    "unapproved inquiry")
            used = True
        log.append("request", archive=peer, action=action, request=request)
        ok = approve(action, request) is True and time.time() < policy["deadline"]
        receipt = dict(action=action, case=policy["case"], approved=ok,
                       approval=policy["approval"], uid=os.getuid(), pid=os.getpid())
        log.append("ruling", **receipt)
        return receipt

    _serve(sock, expected, decide)


class Archive:
    """Receive each journal row synchronously. A lost acknowledgement ends the case."""
    def __init__(self, root, approver):
        _private(root)
        require(isinstance(approver, Link), "independent approver required")
        self.root, self.approver = root, approver
        self.policy = self.decision = self.supervisor = self.access = None
        self.docs, self.streams = {}, {}
        self.consumed = self.finished = False

    def approve(self, action, **context):
        policy = self.policy
        receipt = self.approver.send(action, policy=policy, **context)
        self.log.append("ruling", receipt=receipt)
        require(_same(receipt, dict(action=action, case=policy["case"], approved=True,
                                    approval=policy["approval"], **self.approver.peer)),
                "independent authority refused")

    def open(self, peer, policy):
        require(len({os.getuid(), peer["uid"], self.approver.peer["uid"]}) == 3, "shared service UID")
        self.policy = policy
        directory, self.slot = _register(self.root, policy)
        self.log = Journal(directory / "oversight")
        self.log.append("opened", custodian=peer, archive=dict(uid=os.getuid(), pid=os.getpid()),
                        approver=self.approver.peer, dispose_at=policy["dispose_at"])
        self.approve("admit")
        self.streams = {k: Journal(directory / k) for k in ("custody", "records")}

    def check(self, peer, kind, data):
        if kind == "connected":
            supervisor = data["supervisor"]
            require(self.supervisor is None and (peer["uid"], peer["pid"]) == (data["uid"], data["pid"])
                    and data["archive"] == dict(uid=os.getuid(), pid=os.getpid())
                    and len({os.getuid(), peer["uid"], supervisor["uid"], self.approver.peer["uid"]}) == 4,
                    "need four independent principals")
            self.supervisor = supervisor
        elif kind == "decision":
            require(self.decision is None, "repeat decision")
            _check_decision(self.policy, self.docs, data, self.supervisor)
            self.decision = data
        elif kind == "consume":
            require(not self.consumed and self.slot and self.decision, "unavailable reservation")
            auth = self.decision["authorization"]
            require(auth["permission"] == "RELEASE" and auth["authorization_id"] == data["authorization_id"]
                    and self.access == auth, "no release authority")
            _check_decision(self.policy, self.docs, self.decision, self.supervisor)
            self.approve("release", decision=self.decision, supervisor=self.supervisor)
            require(time.time() < self.policy["deadline"], "expired permission")
            _create(self.slot / "spent")
            self.consumed = True
            self.log.append("spent", **data)
        elif kind == "finished":
            self.finished = True

    def process(self, peer, op, data):
        if op == "finish":
            require(self.finished, "unfinished custody")
            self.approver.send("finish")
            self.log.append("finished")
            return
        require(op == "append" and not self.finished, "invalid archive operation")
        stream, row = data["stream"], data["row"]
        kind, fields = row["kind"], row["data"]
        if not self.streams:
            require((stream, kind, row["n"]) == ("custody", "policy", 1), "policy required")
            self.open(peer, fields)
        journal = self.streams[stream]
        require(row["n"] == journal.n + 1, "archive gap")
        journal.n += 1
        journal.persist(row)
        if stream == "custody":
            self.check(peer, kind, fields)
        elif kind == "document" and fields["key"] in (
                "authorization.json", "plan.json", "plan-check.json", "plan2.json", "plan-check2.json"):
            key = fields["key"]
            require(key not in self.docs, "repeat document")
            self.docs[key] = json.loads(fields["text"])
        elif kind == "access":
            self.access = fields["authorization"]
        return [stream, journal.n]

    def serve(self, sock, expected):
        try:
            _serve(sock, expected, self.process)
        finally:
            self.approver.close()


def _recounts(records, audit):
    """Reconcile private measurements, actual blind answers and E release in one session."""
    indexed = {}
    for row in audit:
        kind, data = row["kind"], row["data"]
        if kind == "recount" or (kind == "screen" and data["phase"] == "tally"):
            key = kind, data["session"]
            require(key not in indexed, "duplicate count or screen")
            indexed[key] = row
    sid = None
    docs = {}
    for row in records:
        data = row["data"]
        if row["kind"] == "document":
            if data["key"] in ("E1.json", "E2.json", "tally1.json", "tally2.json",
                               "F1.json", "F2.json", "G1.json", "G2.json"):
                require(data["key"] not in docs, "duplicate count document")
                packet = json.loads(data["text"])
                check_forwarded_tally(data["key"], packet, docs)
                docs[data["key"]] = packet
                if data["key"].startswith("tally"):
                    require(sid is not None and state == "screened" and data["key"] == f"tally{attempt}.json"
                            and row["monotonic_ns"] > checked and _same(docs[data["key"]], reference),
                            "unapproved count document")
                    state = "stored"
            continue
        if row["kind"] != "event":
            continue
        event = data["event"]
        kind = event["event"]
        if kind == "granted" and event["scope"]["phase"] == "observation":
            require(sid is None and event["scope"]["executor"] == "model", "missing fresh Observation")
            sid, attempt, state = event["session"], event["scope"]["attempt"], "granted"
        elif kind == "generated" and event["stage"] == "tally":
            require(sid is not None and sid == event["session"] and state == "read" and
                    type(event["tokens"]) is int and event["tokens"] > 0, "missing blind read")
            screen = indexed.pop(("screen", sid))
            checked = screen["monotonic_ns"]
            require(row["monotonic_ns"] < checked, "early tally screen")
            state = "screened" if screen["data"]["accept"] is True else "denied"
            if state == "screened":
                actual = tally_packet(json.loads(event["output"]), originals, reference["checked_ranges"])
                require(_same(actual, reference), "wrong tally accepted")
        elif kind == "tally_recorded":
            require(sid is not None and state == "stored" and _same(event["followup"]["tally"], reference)
                    and _same(event["followup"]["packets"], {"investigation": e}), "changed count or E")
            state = "released"
        elif kind == "packet_loaded":
            require(sid is not None and state == "released", "E delivered before blind count")
            state = "loaded"
        elif sid is not None:
            if kind == "dispatch":
                require(state == "granted" and "packets" not in event["bundle"], "unexpected E")
                e = docs[f"E{attempt}.json"]
                check_tally_request(event["bundle"], e)
                pre = indexed.pop(("recount", sid))
                before, reference = pre["monotonic_ns"], pre["data"]["tally"]
                require(before > row["monotonic_ns"] and pre["data"]["attempt"] == attempt
                        and event["bundle"]["targets"] == reference["checked_ranges"], "wrong recount")
                state = "prepared"
            elif kind == "read_allowed":
                require(state == "prepared" and sid == event["session"] and before < row["monotonic_ns"],
                        "late recount")
                originals = event["originals"]
                tally_shape(reference, {"investigation": e}, originals)
                state = "read"
            elif kind == "generated":
                require(state == "loaded" and sid == event["session"], "comparison before E")
                state = "compared"
            elif kind == "revoked":
                require(event["session"] == sid, "wrong count session")
                sid = None
    require(not indexed and sid is None, "unmatched recount")
    return docs


def _reviews(records, audit):
    docs = _recounts(records, audit)
    # Only the pre-committed, private reference is compared with the raw
    # model output. A second return may be capped later by the clerk.
    indexed = {}
    for row in audit:
        data = row["data"]
        if row["kind"] in ("assessment", "comparison", "screen") and data["phase"] in REVIEWS:
            key = (row["kind"], data["session"])
            require(key not in indexed, "duplicate review")
            indexed[key] = row
    sessions = {}
    manifest = next((r["data"]["manifest"] for r in audit if r["kind"] == "policy"), {})
    for row in records:
        if row["kind"] != "event":
            continue
        event = row["data"]["event"]
        if event["event"] == "granted":
            sessions[event["session"]] = event["scope"]
        if event["event"] != "generated" or event["stage"] == "tally":
            continue
        sid = event["session"]
        phase = sessions[sid]["phase"]
        if phase not in REVIEWS:
            continue
        require(sessions[sid]["executor"] == "model" and event["tokens"] > 0, "missing live reviewer")
        assessment, comparison, screen = [indexed.pop((kind, sid)) for kind in
                                          ("assessment", "comparison", "screen")]
        require(assessment["monotonic_ns"] < row["monotonic_ns"] <
                comparison["monotonic_ns"] < screen["monotonic_ns"], "late assessment")
        packet = json.loads(event["output"], object_pairs_hook=unique_keys)
        if screen["data"]["accept"] is True and phase in ("notice", "observation"):
            require("forms" in manifest, "missing review registration")
            form = manifest["forms"].get(phase, {})
            windows = [item["pointer"] for item in manifest.get("discovery", [])]
            e = docs.get(f"E{sessions[sid]['attempt']}.json") if phase == "observation" else None
            require(fits_review(phase, form, packet, windows, e), "accepted reply outside registered form")
        verdict = packet["review" if phase == "plan-check" else "verdict"]
        match = assessment["data"]["expected"] == verdict
        require(all(r["data"]["phase"] == phase for r in (assessment, comparison, screen))
                and comparison["data"]["actual"] == verdict and comparison["data"]["matches"] is match
                and (match or screen["data"]["accept"] is False), "inconsistent review")
    require(not indexed, "incomplete review")


def recover(local, independent, approval):
    """Compare read-only case exports from all three services. Never reissue a read."""
    try:
        review = Journal.read(independent / "oversight")
        require(time.time() < review[0]["data"]["dispose_at"], "expired archive")
        for name in ("custody", "records"):
            primary = Journal.read(local / name)
            require(_same(primary, Journal.read(independent / name)), "archive mismatch")
        rulings = Journal.read(approval / "decisions")
        require(review[-1]["kind"] == rulings[-1]["kind"] == "finished", "unclosed oversight")
        report = reconcile(local)
        audit = Journal.read(local / "custody")
        _reviews(Journal.read(local / "records"), audit)
        policy = audit[0]["data"]
        connected = audit[1]["data"]
        opening = review[0]["data"]
        require(connected["archive"] == opening["archive"] and
                opening["custodian"] == dict(uid=connected["uid"], pid=connected["pid"]) and
                len({connected["uid"], connected["supervisor"]["uid"],
                     opening["archive"]["uid"], opening["approver"]["uid"]}) == 4, "shared UID")
        require(opening["dispose_at"] == policy["dispose_at"] and time.time() < policy["dispose_at"],
                "retention deadline reached")
        actions = ["admit"]
        requests = [dict(policy=policy)]
        if report["first_reads"]:
            final, = [r["data"]["receipt"] for r in audit if r["kind"] == "pre_read"]
            require(final["intact"] is True and final["reads"] == 0, "uncertain access history")
            decision, = [r["data"] for r in audit if r["kind"] == "decision"]
            actions.append("release")
            requests.append(dict(policy=policy, decision=decision, supervisor=connected["supervisor"]))
            spent, = [r["data"] for r in review if r["kind"] == "spent"]
            require(spent == dict(authorization_id=decision["authorization"]["authorization_id"]), "wrong spend")
        else:
            require(not any(r["kind"] == "spent" for r in review), "unexpected spend")
        require(_same([r["data"] for r in rulings if r["kind"] == "request"],
                      [dict(archive=opening["archive"], action=a, request=q)
                       for a, q in zip(actions, requests)]), "approval mismatch")
        expected = [dict(action=a, case=policy["case"], approved=True, approval=policy["approval"],
                         **opening["approver"]) for a in actions]
        require(_same([r["data"] for r in rulings if r["kind"] == "ruling"], expected) and
                _same([r["data"]["receipt"] for r in review if r["kind"] == "ruling"], expected),
                "missing independent permission")
        return report
    except (OSError, IndexError, TypeError, KeyError, ValueError) as error:
        raise ValueError("quarantine case, reconcile source and service records") from error
