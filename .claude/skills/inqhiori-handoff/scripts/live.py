"""One local model session per role. The supervisor owns every source and state transition."""

import json
import math
import re
import time
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import channel
import custody
import layouts
import handoff
from handoff import require

TOOL = {"tool": "read_original", "arguments": {}}
AFTER = {"investigation", "observation", "reflection", "integrate"}
WORKER = Path(__file__).with_name("model_worker.py")
CUSTODY = ("custody.authorization", "custody.release")
MAX_BYTES = 64 * 1024


@dataclass(frozen=True)
class Source:
    """Approved immutable snapshot. Coordinates refer to the full original."""
    name: str
    version: str
    text: str
    first: int = 1
    last: int | None = None

    def __post_init__(self):
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", self.name)
                and self.version.strip() and isinstance(self.text, str), "invalid snapshot")
        size = len(self.text.splitlines())
        if self.last is None:
            object.__setattr__(self, "last", size)
        require(type(self.first) is type(self.last) is int and 1 <= self.first <= self.last <= size,
                "invalid evidence window")

    @property
    def pointer(self):
        return f"{self.name}:{self.first}-{self.last}"

    def view(self):
        # Preserve one-based positions. No data before or after the grant.
        lines = self.text.splitlines(keepends=True)
        return "\n" * (self.first - 1) + "".join(lines[self.first - 1:self.last])


def decode(raw):
    value = json.loads(raw, object_pairs_hook=handoff.unique_keys)
    require(type(value) is dict, "expected a single object")
    return value


class Session:
    """Private endpoint. Authority is the dedicated pipe, never a model-supplied ID."""
    def __init__(self, image, scope, sources, form, log, deadline, compare_form=None, *, memory_mib=2048):
        self.memory_mib = channel.worker_memory(memory_mib)
        self.image = image
        self.compare_form = compare_form
        self.recount = None
        self.scope = dict(scope, session=uuid4().hex, expires_ns=deadline,
                          windows={s.pointer: s.version for s in sources})
        self.gate = scope["phase"] == "gate"
        self.scope["executor"] = "preserve" if self.gate else "model"
        self.instructions = {"tools": [TOOL], "form": form, "preserve": self.gate}
        self.views = {s.name: s.view() for s in sources}
        require(len(self.views) == len(sources) > 0, "duplicate or empty source set")
        require(len(json.dumps(self.views).encode()) <= MAX_BYTES, "evidence exceeds delivery limit")
        self.staged = scope["phase"] == "observation"
        self.read_views = {} if self.staged else self.views
        self.log = log
        self.state = "open"
        self.worker = WORKER.read_text(encoding="utf-8")

    def prepare(self, packets):
        """Select an extent from the grant. No count, label or choice is supplied."""
        self.check("open")
        phase = self.scope["phase"]
        form = self.instructions["form"]
        if not self.staged and "lengths" not in form:
            return None
        targets = None
        if self.staged:
            investigation = packets["investigation"]
            targets = handoff.tally_targets(investigation)
            self.read_views = handoff.blind_sources(self.views, investigation)
        self.instructions["form"] = handoff.measurement_form(
            form, self.read_views, targets, windows=self.scope["windows"])
        return handoff.measurement_role("tally" if self.staged else phase)

    def emit(self, kind, **data):
        return channel.event(self.log, kind, session=self.scope["session"], **data)

    def check(self, state):
        require(self.state == state and time.monotonic_ns() < self.scope["expires_ns"],
                "closed, expired or out-of-order session")

    def read(self, raw):
        try:
            self.check("open")
            self.state = "consumed"
            require(decode(raw) == TOOL, "only read_original() is allowed")
            require(self.read_views, "blind inputs not prepared")
            windows = {k: v for k, v in self.scope["windows"].items() if handoff.span(k)[0] in self.read_views}
            self.emit("read_allowed", call=TOOL, windows=windows, originals=self.read_views)
            return {"originals": self.read_views}
        except Exception:
            self.state = "revoked"
            self.emit("read_denied")
            raise

    def answer(self, raw, stage):
        blind = self.scope["phase"] == "observation"
        expected = "tally" if blind and self.state == "consumed" else "packet"
        require(stage == expected, "out-of-order model output")
        self.check("counted" if blind and stage == "packet" else "consumed")
        result = decode(raw)
        require(set(result) == {"output", "tokens"} and type(result["tokens"]) is int
                and (result["tokens"] == 0 if self.gate else result["tokens"] > 0), "missing model output")
        packet = result["output"]
        require(isinstance(packet, str), "model must return JSON text")
        decode(packet)
        self.state = "counted" if stage == "tally" else "answered"
        receipt = self.emit("generated", stage=stage, tokens=result["tokens"], output=packet)
        if stage == "tally":
            # Only after this exact answer passed the custodian's independent count.
            self.recount = receipt
        return packet.encode()

    def revoke(self):
        self.state = "revoked"
        self.views = {}
        self.read_views = {}
        self.recount = None
        self.emit("revoked")


class Controller:
    """Single writer. Use a separate, trusted custodian and an append-only log."""

    def __init__(self, case, log, *, discovery, terms=None, reserved=None,
                 image="inqhiori-local:qwen3", forms=None, timeout=90, link=None, memory_mib=2048):
        self.memory_mib = channel.worker_memory(memory_mib)
        self.case = case
        self.history = handoff.history_for(case)
        self.discovery = tuple(discovery)
        self.terms, self.reserved = terms, reserved
        self.result = None
        self.stopped = False
        self.forms = layouts.compile_forms(forms or {})
        require(math.isfinite(timeout) and timeout > 0, "deadline required")
        self.timeout = timeout
        names = [s.name.casefold() for s in self.discovery]
        require(names and set(names).isdisjoint(CUSTODY) and len(set(names)) == len(names), "need distinct discovery originals")
        if "restart_window" in self.history:
            require([s.pointer for s in self.discovery] == [self.history["restart_window"]],
                    "grant only the narrower restart window")
        # Refuse incompatible extents before opening any role or releasing an outcome.
        notice_form = self.forms.get("notice", {})
        if "lengths" in notice_form:
            handoff.measurement_form(notice_form, {s.name: s.view() for s in self.discovery},
                                     windows=[s.pointer for s in self.discovery])
        if self.history["tier"] == "full":
            # The minimal controller only supports disjoint files with fixed line windows.
            require(isinstance(terms, Source) and isinstance(reserved, tuple) and len(reserved) == 2,
                    "full work requires terms and a reservation")
            name, lo, hi = handoff.span(reserved[0])
            require(terms.name.casefold() not in (*names, *CUSTODY)
                    and name.casefold() not in (*names, terms.name.casefold(), *CUSTODY)
                    and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name)
                    and math.isfinite(hi) and reserved == (f"{name}:{lo}-{hi}", reserved[1])
                    and reserved[1].strip(), "reserve a separate, versioned outcome window")
            size = hi - lo + 1
            handoff.measurement_form(self.forms.get("tally", {}), {}, [reserved[0]])
            if "observation" in self.forms:
                require(any(len(row["evidence_checks"]) == size and row.get("status") == "VALID"
                            for row in forms["observation"]["layouts"]),
                        "result extent outside the registered comparison form")
        else:
            require(terms is None and reserved is None, "light work gets discovery only")
        self.image = channel.docker("image", "inspect", "-f", "{{.Id}}", image)
        require(re.fullmatch(r"sha256:[0-9a-f]{64}", self.image), "missing local runtime")
        require(isinstance(link, custody.Link), "authenticated custody link required")
        self.link = link
        self.link.bind(case, image=self.image, forms=self.forms, reserved=reserved,
                       discovery=[custody.snapshot(s) for s in self.discovery],
                       terms=custody.snapshot(terms) if terms else None)

        def record(event):
            # Never deliver evidence, release E or accept a packet ahead of durable screening.
            receipt = self.link.event(event)
            log(event)
            return receipt

        self.log = record
        channel.event(self.log, "configured", case=self.history["case_id"], image=self.image,
                      tools=[TOOL], reserved=reserved, timeout=timeout, forms=self.forms, memory_mib=self.memory_mib)

    def pending(self):
        require(not self.stopped, "controller stopped")
        require(handoff.history_for(self.case) == self.history, "case identity changed")
        return handoff.next_step(self.case, self.history)

    def stop(self):
        self.stopped = True
        try:
            handoff.record(self.case, "close", '{"reason":"Live dispatch or custody failure"}')
        except ValueError:
            # A terminal verdict already closed the case.
            if not (self.case / "closed.txt").exists():
                require(handoff.next_step(self.case, self.history)[0] is None, "case still open")

    def authorize(self, permission):
        """Only the authenticated supervisor requests a decision for the active plan."""
        try:
            phase, _, _, accepted = self.pending()
            require(phase == "authorize", "authorization unavailable")
            request = dict(supervisor=self.link.name, permission=permission,
                           results_pointer=self.reserved[0],
                           plan_recorded_at=accepted["plan"]["recorded_at"])
            return json.loads(handoff.record(self.case, "authorize", json.dumps(request)))
        except Exception:
            self.stop()
            raise

    def finish(self):
        """Close the private channel. Never resume an interrupted dispatch."""
        try:
            require(self.stopped or self.pending()[0] is None, "case still open")
            self.link.send("finish")
        finally:
            self.stopped = True
            self.link.close()

    def release(self):
        """Invoke the trusted source service only after current clearance and RELEASE."""
        try:
            phase, _, _, accepted = self.pending()
            require(phase == "release" and self.result is None, "release unavailable")
            auth = accepted["authorization"]
            require(auth["results_pointer"] == self.reserved[0], "unregistered release")
            result = self.link.release(auth)
            access, view = result["receipt"], result["source"]
            name, first, last = handoff.span(view["pointer"])
            source = Source(name, view["version"], view["text"], first, last)
            require((source.pointer, source.version) == self.reserved, "wrong outcome snapshot")
            handoff.record(self.case, "release", json.dumps(access))
            self.result = source
        except Exception:
            self.stop()
            raise

    def sources(self, phase, accepted, stop):
        sources = list(self.discovery)
        if phase not in ("identify", "notice", "gate"):
            sources.append(self.terms)
        if phase in AFTER:
            receipt = accepted["receipt"]
            if receipt["permission"] == "RELEASE":
                require(self.result and (self.result.pointer, self.result.version) == self.reserved,
                        "released original unavailable")
                sources.append(self.result)
            if stop is not None:
                names = {s.name.casefold() for s in sources}
                names.update((*CUSTODY, handoff.span(self.reserved[0])[0].casefold()))
                require(stop.name.casefold() not in names, "stop requires separate original")
                sources.append(stop)
            if phase in ("observation", "integrate"):
                # Pass factual receipts only, never clearance prose or E before tally.
                for key in ("authorization", "release"):
                    path = self.case / f"{key}.json"
                    if path.exists():
                        sources.append(Source(f"custody.{key}", receipt["authorization_id"],
                                              path.read_text(encoding="utf-8")))
        else:
            require(stop is None, "premature stop record")
        return tuple(sources)

    def dispatch(self, *, stop=None):
        """Advance one pending role. The caller cannot select its identity or packet."""
        try:
            phase, _, attempt, accepted = self.pending()
            require(phase != "observation", "interrupted blind review requires closure")
            if phase == "tally":
                phase = "observation"
            require(phase in channel.INPUTS, "no fresh role pending")
            sources = self.sources(phase, accepted, stop)
            scope = dict(case=self.history["case_id"], phase=phase, attempt=attempt,
                         revision=accepted.get("scope", {}).get("revision"),
                         fresh=True, tools=[TOOL])
            form = self.forms.get("tally" if phase == "observation" else phase, {})
            session = Session(self.image, scope, sources, form, self.log,
                              time.monotonic_ns() + int(self.timeout * 1e9),
                              self.forms.get("observation", {}), memory_mib=self.memory_mib)
            try:
                session.emit("granted", scope=session.scope)
                result = channel.dispatch(self.case, None, session.views,
                                          {phase: [s.name for s in sources]}, self.log,
                                          timeout=self.timeout, _live=session)
                if phase == "plan":
                    require(result["results_pointer"] == self.reserved[0]
                            and handoff.within(result["terms_pointer"], self.terms.pointer),
                            "plan outside approved windows")
                if phase == "notice":
                    require(result.get("inspected_ranges") == [s.pointer for s in sources],
                            "report all discovery windows")
                return result
            finally:
                session.revoke()
        except Exception:
            self.stop()
            raise
