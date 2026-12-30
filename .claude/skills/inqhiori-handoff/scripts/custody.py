"""Linux, one private connection and one durable case per supervised inquiry.

The separately launched custodian owns the approved manifest, independent
screening policy, sealed source and archive. No role can address this service.
"""
import copy
import json
import math
import os
import socket
import struct
import time
from datetime import datetime, timezone

import handoff
import layouts
from handoff import require

LIMIT = 2 ** 20
REVIEWS = {
    "notice": {"PASS_TO_GATE", "RETURN_TO_MAKER", "DISMISS"},
    "hypothesize": {"PASS_TO_INVESTIGATION", "RETURN_TO_MAKER", "DISMISS"},
    "plan-check": {"CLEAR", "HOLD", "HOLD_REFRAME"},
    "observation": {"PASS_TO_REFLECTION", "RETURN_TO_MAKER", "DISMISS"},
    "integrate": {"INTEGRATE", "ITERATE", "INTEGRATE_AND_ITERATE", "RECORD_NULL",
                  "RECORD_UNRESOLVED", "RETURN_TO_MAKER", "DISMISS"},
}


def now():
    return datetime.now(timezone.utc).isoformat()


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Journal:
    """Exclusive, sequenced, crash-visible records. Never resume or overwrite."""
    def __init__(self, directory, replica=None):
        self.replica = replica
        self.directory = directory
        directory.mkdir(mode=0o700)
        _sync(directory.parent)
        self.n = 0

    def append(self, kind, **fields):
        self.n += 1
        entry = dict(n=self.n, utc=now(), monotonic_ns=time.monotonic_ns(),
                     kind=kind, data=fields)
        self.persist(entry)
        if self.replica is not None:
            ack = self.replica.send("append", stream=self.directory.name, row=entry)
            require(ack == [self.directory.name, self.n], "missing archive acknowledgement")
        return entry

    def persist(self, entry):
        raw = json.dumps(entry, allow_nan=False).encode() + b"\n"
        path = self.directory / f"{self.n:06}.json"
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        _sync(self.directory)

    @staticmethod
    def read(directory):
        rows = []
        for i, path in enumerate(sorted(directory.iterdir()), 1):
            require(path.name == f"{i:06}.json", "journal gap")
            row = handoff.read(path)
            require(row["n"] == i and (not rows or row["monotonic_ns"] >= rows[-1]["monotonic_ns"]),
                    "journal order")
            rows.append(row)
        require(rows, "empty journal")
        return rows


def _peer(sock, expected):
    require(sock.family == socket.AF_UNIX, "local custody socket required")
    pid, uid, _ = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    require(pid > 0 and pid != os.getpid() and (pid, uid) == expected, "unexpected custody peer")
    require(uid > 0 and os.getuid() > 0 and uid != os.getuid(), "independent service account required")
    return dict(pid=pid, uid=uid)


def _send(sock, obj):
    raw = json.dumps(obj, allow_nan=False).encode() + b"\n"
    require(len(raw) <= LIMIT, "custody record too large")
    sock.sendall(raw)


def _receive(stream):
    raw = stream.readline(LIMIT + 1)
    require(0 < len(raw) <= LIMIT and raw.endswith(b"\n"), "lost custody connection")
    return json.loads(raw, object_pairs_hook=handoff.unique_keys)


class Link:
    """Connected supervisor side. The launcher supplies both expected identities."""
    def __init__(self, sock, expected):
        self.peer = _peer(sock, expected)
        self.name = f"uid-{os.getuid()}-pid-{os.getpid()}"
        self.sock = sock
        self.stream = sock.makefile("rb")
        self.n = 0

    def send(self, kind, **payload):
        self.n += 1
        try:
            _send(self.sock, dict(n=self.n, kind=kind, data=payload))
            reply = _receive(self.stream)
            require(reply["n"] == self.n, "invalid custody receipt")
            result = reply["result"]
        except BaseException:
            self.close()
            raise

        require("denied" not in reply, "custody refused operation")
        return result

    def close(self):
        self.stream.close()
        self.sock.close()

    def bind(self, case, **configuration):
        require(set(case.entries) == {"case.json"}, "start a fresh supervised case")
        self.send("register", history=handoff.history_for(case), **configuration)
        case.archive = lambda key, raw: self.send("document", key=key, text=raw.decode())

    def event(self, event):
        return self.send("event", event=event)

    def release(self, authorization):
        return self.send("access", authorization=authorization)


def snapshot(source):
    return dict(pointer=source.pointer, version=source.version, text=source.view())


def check_tally_request(bundle, investigation):
    request = handoff.tally_request(investigation)
    require(set(bundle) == {"role", "form", "tools", "preserve"} | request.keys()
            and all(bundle[k] == v for k, v in request.items()), "wrong blind targets or metric")


def check_forwarded_tally(key, packet, docs):
    """A second Investigation has its own count. Both G submissions inherit the final F."""
    if key in ("F1.json", "F2.json"):
        if packet.get("verdict") != "PASS_TO_REFLECTION":
            return
        attempt = key[1]
    elif key in ("G1.json", "G2.json"):
        attempt = "2" if "F2.json" in docs else "1"
        require(docs[f"F{attempt}.json"]["verdict"] == "PASS_TO_REFLECTION", "missing passing observation")
    else:
        return
    require(handoff.same_record(packet.get("blind_tally"), docs[f"tally{attempt}.json"]),
            "count changed downstream")
    if key.startswith("G"):
        handoff.check_direction(packet["finding"], docs[f"E{attempt}.json"]["plan"], packet["blind_tally"])


class Custodian:
    """Run on the storage side. Policy functions and originals come from the operator."""
    def __init__(self, root, *, history, deadline, approval, retention, image, forms,
                 discovery, terms=None, reserved=None, stop=None, identities,
                 screen, authorize, inspect_seal, read_once, lifecycle, replica=None,
                 purpose=None, dispose_at=None, judge=None, recount=None):
        require(math.isfinite(deadline) and deadline > time.time(), "expired authority")
        require(approval.strip() and retention.strip(), "missing approval or retention")
        self.history, self.deadline = copy.deepcopy(history), deadline
        self.manifest = dict(image=image, forms=copy.deepcopy(forms), discovery=list(map(snapshot, discovery)),
                             terms=snapshot(terms) if terms else None,
                             reserved=list(reserved) if reserved else None)
        self.stop = snapshot(stop) if stop else None
        locations = [v["pointer"] for v in [*self.manifest["discovery"], self.manifest["terms"], self.stop] if v]
        if reserved:
            locations.append(reserved[0])
        ids = [v.strip().casefold() for v in identities.values()]
        require(len(ids) == len(set(ids)) == len(locations) and all(ids) and set(locations) == identities.keys(),
                "require distinct canonical source identities")
        self.lifecycle = lifecycle
        self.judge, self.expected = judge, None
        self.recount, self.reference = recount, None
        self.screen, self.authorize = screen, authorize
        self.worker = None
        self.sessions = set()
        self.inspect_seal, self.read_once = inspect_seal, read_once
        self.docs, self.screened = {}, {}
        self.result = self.auth = self.grant = None
        self.used = self.registered = self.failed = False
        root.mkdir(mode=0o700)
        _sync(root.parent)
        self.replica = replica
        self.audit = Journal(root / "custody", replica)
        self.archive = Journal(root / "records", replica)
        self.audit.append("policy", case=history["case_id"], history=self.history,
                          purpose=purpose, dispose_at=dispose_at, deadline=deadline, approval=approval,
                          retention=retention, identities=identities, manifest=self.manifest, stop=self.stop)

    def check_seal(self):
        if self.manifest["reserved"] and not self.used:
            receipt = self.inspect_seal()
            require(receipt["intact"] is True and receipt["reads"] == 0, "prior access")
            self.audit.append("sealed", receipt=receipt)

    def review_access(self, auth):
        require(not self.used and self.grant is None and self.manifest["reserved"], "unavailable release")
        revision = 2 if "plan2.json" in self.docs else 1
        suffix = "2" if revision == 2 else ""
        plan = self.docs[f"plan{suffix}.json"]
        check = self.docs[f"plan-check{suffix}.json"]
        if revision == 2:
            require(self.docs["plan-check.json"]["review"] == "HOLD", "revision not authorized")
        require(check["review"] == "CLEAR" and plan["review_requested"] is True, "review required")
        expected = handoff.scope(self.history, plan, revision, check["recorded_at"])
        require(all(auth[k] == v for k, v in expected.items()) and auth["supervisor"] == self.supervisor,
                "wrong principal, case or plan")
        require(handoff.utc(plan["recorded_at"]) <= handoff.utc(check["recorded_at"]) <=
                handoff.utc(auth["authorized_at"]) <= datetime.now(timezone.utc), "invalid permission time")
        require(plan["results_pointer"] == self.manifest["reserved"][0] and
                handoff.within(plan["terms_pointer"], self.manifest["terms"]["pointer"]),
                "unapproved source")
        require(time.time() < self.deadline, "expired release")
        return plan, check

    def document(self, key, text):
        require(key not in self.docs, "duplicate document")
        packet = text if key == "closed.txt" else json.loads(text, object_pairs_hook=handoff.unique_keys)
        if key in ("plan.json", "plan-check.json", "plan2.json", "plan-check2.json"):
            phase = key.split(".")[0].rstrip("2")
            raw = self.screened.pop((phase, 2 if "2" in key else 1))
            require(all(packet[k] == v for k, v in raw.items()), "changed screened plan")
        if key in ("tally1.json", "tally2.json"):
            require(self.grant and self.grant["phase"] == "observation" and
                    key == f"tally{self.grant['attempt']}.json" and
                    handoff.same_record(packet, self.screened["tally", self.grant["attempt"]]),
                    "changed or unapproved tally")
        if key == "authorization.json":
            plan, check = self.review_access(packet)
            disposition = packet["permission"]
            require(disposition in ("WITHHOLD", "RELEASE"), "permission required")
            if disposition == "RELEASE":
                require(self.authorize(packet.copy(), copy.deepcopy(plan), check.copy()) is True, "approval denied")
            self.audit.append("decision", authorization=packet, plan=plan, review=check)
            self.auth = packet
        if key == "release.json":
            require(self.used and self.result and self.result["receipt"] == packet, "missing first read")
        check_forwarded_tally(key, packet, self.docs)
        self.docs[key] = packet

    def originals(self, phase):
        sources = self.manifest["discovery"].copy()
        if phase not in ("identify", "notice", "gate"):
            sources.append(self.manifest["terms"])
        if phase in ("investigation", "observation", "reflection", "integrate"):
            require(self.auth, "permission missing")
            if self.auth["permission"] == "RELEASE":
                require("release.json" in self.docs, "outcome not released")
                sources.append(self.result["source"])
            if self.stop:
                sources.append(self.stop)
            if phase in ("observation", "integrate"):
                for key in ("authorization", "release"):
                    if key + ".json" in self.docs:
                        text = json.dumps(self.docs[key + ".json"], indent=2) + "\n"
                        sources.append(dict(pointer=f"custody.{key}:1-{len(text.splitlines())}",
                                            version=self.auth["authorization_id"], text=text))
        return sources

    def assess(self, phase, bundle):
        # The reference is committed privately before a Checker sees its packet.
        # Never send it to either worker or use it as a replacement verdict.
        require(self.expected is None and self.grant["executor"] == "model",
                "fresh live checker required")
        originals = {x["pointer"].split(":")[0]:x["text"] for x in self.originals(phase)}
        packet = copy.deepcopy(bundle["packets"])
        decision = self.judge(phase, packet, originals)
        handoff.fields(decision, ("expected", "basis"))
        require(decision["expected"] in REVIEWS[phase], "missing independent disposition")
        self.audit.append("assessment", session=self.grant["session"], phase=phase, **decision)
        self.expected = decision["expected"]

    def prepare_count(self, bundle):
        """Commit a source-only measurement privately, before the blind read."""
        require(callable(self.recount) and self.reference is None and self.read is None,
                "fresh independent recount required")
        require(self.grant["executor"] == "model", "blind tally must precede E")
        attempt = self.grant["attempt"]
        e = self.docs[f"E{attempt}.json"]
        raw = self.screened["investigation", attempt]
        plan = self.docs["plan2.json" if "plan2.json" in self.docs else "plan.json"]
        receipt = {**self.auth, **self.docs.get("release.json", {"first_access_at": None})}
        require(handoff.same_record(e, dict(raw, plan=plan, release_receipt=receipt)),
                "investigation changed after screening")
        check_tally_request(bundle, e)
        require(plan["results_pointer"] == self.manifest["reserved"][0], "wrong blind targets")
        # No Maker text, labels, predictions or prior records go to the counter.
        records = [self.manifest["terms"]]
        if self.auth["permission"] == "RELEASE":
            records.append(self.result["source"])
        if self.stop:
            records.append(self.stop)
        originals = {row["pointer"].split(":")[0]: row["text"] for row in records}
        reference = handoff.independent_count(self.recount, e, originals)
        handoff.tally_shape(reference, {"investigation": e}, originals)
        self.reference = copy.deepcopy(reference)
        self.audit.append("recount", session=self.grant["session"], attempt=attempt, tally=reference)

    def event(self, event):
        kind = event["event"]
        if kind == "granted":
            self.check_seal()
            s = event["scope"]
            require(self.grant is None and s["case"] == self.history["case_id"]
                    and s["session"] == event["session"], "wrong grant")
            require(s["session"] not in self.sessions and s["fresh"] is True, "reused session")
            self.sessions.add(s["session"])
            sources = self.originals(s["phase"])
            require(s["windows"] == {v["pointer"]:v["version"] for v in sources}, "unapproved grant")
            require(self.expected is None, "prior assessment unfinished")
            self.grant, self.read = s, None
        elif kind == "dispatch":
            phase = self.grant["phase"]
            form = self.manifest["forms"].get("tally" if phase == "observation" else phase, {})
            if phase == "observation" or "lengths" in form:
                bundle = event["bundle"]
                step = "tally" if phase == "observation" else phase
                require(bundle["role"] == handoff.measurement_role(step), "wrong measurement stage")
                originals = {v["pointer"].split(":")[0]: v["text"] for v in self.originals(phase)}
                targets = bundle["targets"] if phase == "observation" else None
                form = handoff.measurement_form(form, originals, targets, windows=self.grant["windows"])
            require(phase == event["phase"] and event["bundle"]["form"] == form,
                    "unregistered role layout")
            if phase == "observation":
                self.prepare_count(event["bundle"])
            elif phase in REVIEWS:
                self.assess(phase, event["bundle"])
        elif kind == "tally_recorded":
            require(self.grant["phase"] == "observation" and
                    ("tally", self.grant["attempt"]) in self.screened, "unscreened tally")
            attempt = self.grant["attempt"]
            followup = event["followup"]
            require(handoff.same_record(followup["packets"], {"investigation": self.docs[f"E{attempt}.json"]})
                    and all(handoff.same_record(self.reference, t) for t in (
                        self.screened["tally", attempt], self.docs[f"tally{attempt}.json"], followup["tally"])),
                    "changed tally or E")
            approved = {v["pointer"].split(":")[0]: v["text"] for v in self.originals("observation")}
            require(followup.get("originals") == approved and followup.get("role") == handoff.measurement_role("observation"),
                    "wrong comparison inputs")
            self.read = approved
            registered = self.manifest["forms"].get("observation", {})
            require(followup["form"] == handoff.comparison_form(registered, self.docs[f"E{attempt}.json"]),
                    "unregistered comparison layout")
            self.assess("observation", followup)
        elif kind == "launch":
            require(self.grant["session"] == event["session"] and not self.worker, "wrong launch")
            self.worker = event["worker"]
        elif kind == "removed":
            require(self.worker == event["worker"], "wrong worker")
            records = self.lifecycle(self.worker)
            self.audit.append("lifecycle", worker=self.worker, records=records)
            check_lifecycle(self.worker, records)
            self.worker = None
        elif kind == "read_allowed":
            require(self.grant["session"] == event["session"] and self.read is None, "wrong reader")
            sources = self.originals(self.grant["phase"])
            allowed = {v["pointer"].split(":")[0]: v["text"] for v in sources}
            if self.grant["phase"] == "observation":
                allowed = handoff.blind_sources(allowed, self.docs[f"E{self.grant['attempt']}.json"])
            require(event["originals"] == allowed, "different source bytes")
            self.read = event["originals"]
        elif kind == "generated":
            require(self.grant["session"] == event["session"] and self.read is not None, "no matching read")
            phase = "tally" if event["stage"] == "tally" else self.grant["phase"]
            packet = json.loads(event["output"], object_pairs_hook=handoff.unique_keys)
            form = self.manifest["forms"].get(phase, {})
            investigation = self.docs.get(f"E{self.grant['attempt']}.json") if phase == "observation" else None
            if layouts.fits_review(phase, form, packet, self.grant["windows"], investigation):
                decision = self.screen(phase, copy.deepcopy(packet), self.read.copy())
            else:
                decision = dict(accept=False, reason="reply outside the registered review form")
            handoff.fields(decision, ("reason",), ("accept",))
            if phase == "tally":
                require(self.grant["phase"] == "observation" and self.reference is not None
                        and (phase, self.grant["attempt"]) not in self.screened,
                        "unregistered or repeated blind measurement")
                try:
                    packet = handoff.tally_packet(packet, self.read, self.reference["checked_ranges"],
                                                  rows_required="lengths" in self.manifest["forms"].get("tally", {}))
                except ValueError:
                    decision = dict(accept=False, reason="invalid target reading")
                if (type(event.get("tokens")) is not int or event["tokens"] <= 0
                        or not handoff.same_record(packet, self.reference)):
                    decision = dict(accept=False, reason="independent recount disagreement")
            if phase in REVIEWS:
                key = "review" if phase == "plan-check" else "verdict"
                actual = packet.get(key)
                matches = (self.expected is not None and self.expected == actual and
                           type(event.get("tokens")) is int and event["tokens"] > 0)
                self.audit.append("comparison", phase=phase, session=event["session"],
                                  actual=actual, matches=matches)
                self.expected = None
                if not matches:
                    decision = dict(accept=False, reason="independent review disagreement")
            self.audit.append("screen", phase=phase, session=event["session"], **decision)
            require(decision["accept"] is True, "packet screening stopped")
            self.screened[phase, self.grant["attempt"]] = packet
            if phase == "tally":
                return copy.deepcopy(self.reference)
        elif kind == "revoked":
            require(self.grant["session"] == event["session"], "revocation mismatch")
            self.reference = self.grant = None

    def process(self, kind, data):
        if kind == "register":
            require(not self.registered and data == dict(self.manifest, history=self.history),
                    "unapproved deployment, case or sources")
            self.check_seal()
            self.registered = True
            return
        require(self.registered and "closed.txt" not in self.docs, "case unavailable")
        if kind == "event":
            return self.event(data["event"])
        elif kind == "document":
            self.document(**data)
        elif kind == "access":
            auth = data["authorization"]
            require(self.auth == auth and auth["permission"] == "RELEASE", "withheld or stale permission")
            self.review_access(auth)
            self.check_seal()
            self.used = True
            self.audit.append("consume", authorization_id=auth["authorization_id"])
            # Approval and remote sync can take time. Recheck immediately before reading.
            final = self.inspect_seal()
            require(final["intact"] is True and final["reads"] == 0, "prior access")
            self.audit.append("pre_read", receipt=final)
            require(time.time() < self.deadline, "expired release")
            receipt, source, evidence = self.read_once(auth.copy())
            handoff.check_access(receipt, auth)
            self.audit.append("first_read", receipt=receipt, evidence=evidence)
            require(evidence["reads"] == 1 and evidence["prior_reads"] == 0 and
                    [source.pointer, source.version] == self.manifest["reserved"], "wrong outcome snapshot")
            self.result = dict(receipt=receipt, source=snapshot(source))
            return self.result
        else:
            raise ValueError("unknown custody operation")

    def serve(self, sock, expected):
        """One connection. Any loss of continuity is terminal, including process loss."""
        with sock, sock.makefile("rb") as stream:
            try:
                peer = _peer(sock, expected)
                require(callable(self.judge), "independent review provider required")
                require(not self.manifest["reserved"] or callable(self.recount),
                        "independent recount provider required")
                require(isinstance(self.replica, Link) and self.replica.peer["uid"] != peer["uid"],
                        "separate archive service required")
                self.supervisor = f"uid-{peer['uid']}-pid-{peer['pid']}"
                self.audit.append("connected", supervisor=peer, pid=os.getpid(), uid=os.getuid(),
                                  archive=self.replica.peer)
                n = 0
                while True:
                    req = _receive(stream)
                    n += 1
                    require(req["n"] == n, "custody order")
                    kind, data = req["kind"], req["data"]
                    self.archive.append(kind, **data)
                    if kind == "finish":
                        require(self.registered and self.grant is None and self.worker is None, "unfinished grant")
                        self.check_seal()
                        self.audit.append("finished", records=n, failed=self.failed)
                        self.replica.send("finish")
                        _send(sock, dict(n=n, result=None))
                        return
                    cleanup = (kind == "document" and data.get("key") == "closed.txt" or
                               kind == "event" and data["event"]["event"] in ("removed", "revoked"))
                    try:
                        require(cleanup or (not self.failed and time.time() < self.deadline),
                                "case expired or stopped")
                        result = self.process(kind, data)
                    except (ValueError, KeyError, TypeError) as error:
                        self.failed = True
                        self.audit.append("denied", operation=kind, record=n, reason=type(error).__name__)
                        _send(sock, dict(n=n, result=None, denied=True))
                        continue
                    _send(sock, dict(n=n, result=result))
            except BaseException as error:
                self.audit.append("stopped", reason=type(error).__name__, consumed=self.used)
                raise


def reconcile(root):
    """Offline stop/recovery check. Never restart the case or read the sealed original."""
    audit = Journal.read(root / "custody")
    records = Journal.read(root / "records")
    require(audit[0]["kind"] == "policy" and audit[1]["kind"] == "connected", "missing policy")
    require(audit[-1]["kind"] == "finished" and audit[-1]["data"]["records"] == len(records)
            and records[0]["kind"] == "register" and records[-1]["kind"] == "finish",
            "lost service or incomplete archive, quarantine case")
    events = [r["data"]["event"] for r in records if r["kind"] == "event"]
    def entries(kind):
        return [r["data"] for r in audit if r["kind"] == kind]

    def values(event, key):
        return [e[key] for e in events if e["event"] == event]

    grants = values("granted", "session")
    workers = values("launch", "worker")
    require(len(grants) == len(set(grants)) and grants == values("revoked", "session"),
            "outstanding grant")
    require(len(workers) == len(set(workers)) and workers == values("removed", "worker")
            == [d["worker"] for d in entries("lifecycle")], "unreconciled worker")
    for d in entries("lifecycle"):
        check_lifecycle(d["worker"], d["records"])
    decisions = entries("decision")
    permission = decisions[0]["authorization"]["permission"] if decisions else None
    reads = entries("first_read")
    require(len(decisions) <= 1 and len(reads) == len(entries("consume")) == int(permission == "RELEASE"),
            "unreconciled custody")
    docs = {r["data"]["key"]:r["data"]["text"] for r in records if r["kind"] == "document"}
    if decisions:
        require(json.loads(docs["authorization.json"]) == decisions[0]["authorization"],
                "permission record mismatch")
    if reads:
        auth = decisions[0]["authorization"]
        handoff.check_access(reads[0]["receipt"], auth)
        require(json.loads(docs["release.json"]) == reads[0]["receipt"], "release mismatch")
    require(bool(reads) == ("release.json" in docs), "unexpected release")
    screens = entries("screen")
    require(values("generated", "session") == [s["session"] for s in screens], "missing screen")
    stopped = ("closed.txt" in docs or entries("denied") or
               any(s["accept"] is not True for s in screens))
    if not stopped:
        require(any(key in docs for key in ("B1.json", "B2.json", "D1.json", "D2.json",
                    "H1.json", "H2.json")), "no completed review")
        require(grants == values("read_allowed", "session") == values("launch", "session"),
                "incomplete read trail")
        require(workers == values("created", "worker"), "missing creation")
    return dict(status="STOPPED" if stopped else "RECONCILED", sessions=len(grants), workers=len(workers),
                screens=len(screens), permission=permission, first_reads=len(reads))


def check_lifecycle(worker, events):
    """Compare controller names with independent Docker event records."""
    require(events and all(e["worker"] == worker and type(e["time_ns"]) is int for e in events),
            "missing worker witness")
    actions = [e["action"] for e in events]
    require(actions in (["create", "start", "die", "destroy"], ["create", "destroy"])
            and all(a["time_ns"] <= b["time_ns"] for a, b in zip(events, events[1:])),
            "incomplete worker lifecycle")
