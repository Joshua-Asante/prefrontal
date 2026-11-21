"""Local checks for identity test run 2: the workflow templates and the evidence folder.

    python docs/setup/identity-test-run-2/check_templates.py             # check the templates
    python docs/setup/identity-test-run-2/check_templates.py --evidence  # is every artifact there?

Template checks. Part 1 reads each template as text and YAML and checks the rules the
templates were written to. Part 2 runs each template's script against a small fake of
GitHub's REST API on localhost, with fake tokens, including the cases where a test must
report FAIL or NOT RUN, and checks that each run leaves the evidence files README.md lists.

This does NOT run a workflow and does NOT talk to GitHub. The fake answers the way this
file's author expects GitHub to answer, so part 2 checks the scripts' logic and their
verdicts, never GitHub's behaviour.

--evidence reads docs/setup/identity-test-run-2/evidence/ and lists every artifact README.md
requires that is missing or does not match its manifest. It exits 1 while anything is
missing: the controller handoff stays locked. It checks that artifacts exist and are intact.
It does not judge what they show.

Standard library plus PyYAML; needs git for T1.
"""
import base64, hashlib, http.server, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading

import yaml

HERE = pathlib.Path(__file__).resolve().parent
TOKEN_PIN = "actions/create-github-app-token@f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc"
UPLOAD_PIN = "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
ALLOWED_TOKEN_INPUTS = {"app-id", "private-key", "owner", "repositories", "permission-statuses",
                        "permission-checks", "permission-contents", "permission-actions"}
ALLOWED_NAMES = {"vars.CONTROLLER_APP_ID", "secrets.CONTROLLER_APP_PRIVATE_KEY", "vars.T4_SECOND_APP_ID",
                 "secrets.T4_SECOND_APP_PRIVATE_KEY", "vars.T3_DISPATCH_APP_ID", "secrets.T3_DISPATCH_APP_PRIVATE_KEY"}
# The one job that is granted a permission: the T3 negative case, on the controller repository.
JOB_PERMISSIONS = {("identity-test-run2-t3-sender.yml", "as_workflow_token"): {"actions": "write"}}
SHA = "ab" * 20
# The T2 samples are fixed, so these are the values a real run must print. README.md quotes them.
T2_EXPECTED = {
    "ascii": ("c9332fbf6d4510526311b323ba29cb74c179ae2a447b38ab5906febeff73e3e2", 1968, 1968),
    "unicode": ("45e41ab9674373a145930fcdd84bf86798af1ddbea93fb7ce40753aab6a0b6eb", 2072, 2096),
    "large": ("3de5988532ad59bd0d312e238b61458a5be03451ac9fd84cd929a83fa1f04405", 59990, 60014),
}


def pair(*labels):
    return [f"{label}.{ext}" for label in labels for ext in ("request.json", "response.body")]


# Raw artifacts each run must leave, by the "test" field of its manifest.json. README.md,
# "Raw artifacts", lists the same names; part 2 below checks the scripts really write them.
REQUIRED = {
    "T1": ["git-all-refs.txt", "git-refs-reaching-commit.txt",
           *pair("create-on-snapshot-commit", "list-by-sha", "get-by-id", "create-on-unknown-sha")],
    "T2": [f for case in ("ascii", "unicode", "large") for f in
           (f"posted-{case}.txt", f"read-by-id-{case}.txt", f"read-from-list-{case}.txt",
            *pair(f"create-{case}", f"get-{case}", f"list-{case}"))]
          + ["posted-over-limit.txt", *pair("create-over-limit")],
    "T3-actor-log": ["actors.json"],
    "T3-sender-dispatch-app": pair("dispatch"),
    "T3-sender-workflow-token": pair("dispatch"),
    "T4": pair("create-target", "create-control", "patch-control", "patch-target-as-second-app",
               "get-target-as-second-app", "patch-control-after",
               "get-target-after", "create-lookalike-as-second-app", "list-target-name",
               "list-target-name-app-filter", "status-as-controller", "status-as-second-app",
               "list-statuses", "combined-status"),
    "T5": pair("create", "list-all", "list-latest"),
}
# Files Joshua saves by hand into evidence/operator/ (README.md gives the command for each).
OPERATOR = {
    "T1": ["t1-ls-remote.txt"],
    "T4": ["t4-user-status.txt", "t4-user-check-run.txt"],
    "T5": ["t5-ruleset.json", "t5-O11-user-status.txt",
           *[f"t5-O{n}-pr.json" for n in (0, 1, 2, 3, 4, 5, 6, 10, 11)]],
}
failures = []


def check(ok, what):
    print(("ok    " if ok else "WRONG ") + what)
    if not ok:
        failures.append(what)


# ------------------------------------------------------------------ part 1: static rules
def static(path):
    text = path.read_text(encoding="utf-8")
    doc = yaml.safe_load(text)
    n = path.name
    # PyYAML reads the key `on` as the boolean True.
    check(list(doc[True]) == ["workflow_dispatch"], f"{n}: workflow_dispatch is the only trigger")
    check(doc["permissions"] == {}, f"{n}: top-level permissions is empty")
    check(doc["name"] == path.stem, f"{n}: the workflow is named after its file")
    scripts = {}
    for job_id, job in doc["jobs"].items():
        j = f"{n} {job_id}"
        check(job["runs-on"] == "ubuntu-24.04" and isinstance(job["timeout-minutes"], int), f"{j}: runner and timeout")
        check(job.get("permissions") == JOB_PERMISSIONS.get((n, job_id)) and "environment" not in job,
              f"{j}: job permissions are {JOB_PERMISSIONS.get((n, job_id))}")
        uses_workflow_token = False
        for step in job["steps"]:
            uses = step.get("uses", "")
            if uses == TOKEN_PIN:
                w = step["with"]
                check(set(w) <= ALLOWED_TOKEN_INPUTS and w["owner"] == "Joshua-Asante"
                      and w["repositories"] in ("prefrontal", "prefrontal-controller")
                      and any(k.startswith("permission-") for k in w), f"{j}: token step {step['id']} is scoped")
                check(re.fullmatch(r"inputs\.poster == '(controller|second-app)'", step.get("if", "inputs.poster == 'controller'")) is not None,
                      f"{j}: token step {step['id']} has no unexpected condition")
            elif uses == UPLOAD_PIN:
                w = step["with"]
                check(step["if"] == "always()" and set(w) == {"name", "path", "if-no-files-found", "retention-days"}
                      and w["path"] == "${{ runner.temp }}/evidence" and w["if-no-files-found"] == "error"
                      and w["name"].endswith("-${{ github.run_id }}-${{ github.run_attempt }}"),
                      f"{j}: the evidence upload always runs and names the run and attempt")
            else:
                check("uses" not in step, f"{j}: only the two pinned actions are used")
                check("${{" not in step["run"], f"{j}: no expression inside run")
                check(step["shell"] == "python3 {0}", f"{j}: run step uses python3")
                compile(step["run"], n, "exec")
                uses_workflow_token = "${{ github.token }}" in step["env"].values()
                scripts[job_id] = step["run"]
        check(uses_workflow_token == ((n, job_id) in JOB_PERMISSIONS), f"{j}: the workflow's own token is used only by the negative case")
        check(job["steps"][-1].get("uses") == UPLOAD_PIN and job_id in scripts, f"{j}: one script, then the evidence upload")
    names = set(re.findall(r"\b((?:secrets|vars)\.[A-Za-z0-9_]+)", text))
    check(names <= ALLOWED_NAMES, f"{n}: only the named secrets and variables ({sorted(names)})")
    check(not re.search(r"\b(secrets|vars)\.", "".join(scripts.values())), f"{n}: no secret or variable reference in a script")
    return scripts


# ------------------------------------------------------------------ part 2: fake GitHub
class Fake(http.server.BaseHTTPRequestHandler):
    apps = {"tok-controller": 5856890, "tok-second": 4242, "tok-dispatch": 7, "tok-workflow": 15368}
    mode = {}          # switches for the negative cases
    known = set()      # commits the fake repository has
    runs = {}
    statuses = []
    log = []

    def log_message(self, *a):
        pass

    def reply(self, status, obj=None, headers=()):
        body = b"" if obj is None else json.dumps(obj).encode()
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_any(self):
        app = self.apps.get(self.headers.get("Authorization", "").removeprefix("Bearer "))
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else None
        path, _, query = self.path.partition("?")
        Fake.log.append((self.command, path, app))
        mode = self.mode
        if app is None:
            return self.reply(401, {"message": "Bad credentials"})
        # A negative case can make the fake answer one request with an error of its choosing.
        if injected := mode.get("inject", lambda *a: None)(self.command, path, body, app):
            return self.reply(injected[0], {"message": injected[1]}, injected[2:])
        if re.fullmatch(r"/repos/Joshua-Asante/prefrontal-controller/actions/workflows/[^/]+/dispatches", path):
            return self.reply(204) if app in (7, 15368) and self.command == "POST" else self.reply(403, {"message": "Resource not accessible by integration"})
        base = "/repos/Joshua-Asante/prefrontal"
        if self.command == "POST" and path == base + "/check-runs":
            text = body["output"].get("text")
            if body["head_sha"] not in self.known and not mode.get("accept_unknown_sha"):
                return self.reply(422, {"message": "No commit found for SHA: " + body["head_sha"]})
            if text and len(text) > 65535:
                if not mode.get("accept_over") and not mode.get("truncate_over"):
                    return self.reply(422, {"message": "Invalid request. Only 65535 characters are allowed; 65536 were supplied."})
                if mode.get("truncate_over"):
                    text = text[:65535]
            if mode.get("mangle") and text:
                text = text.replace("\U0001f9ea", "?")
            run = {"id": 1000 + len(self.runs), "name": body["name"], "head_sha": body["head_sha"],
                   "status": "completed", "conclusion": body["conclusion"], "completed_at": "2026-11-21T00:00:00Z",
                   "app": {"id": 5856890 if mode.get("forge_app") else app}, "check_suite": {"id": 1},
                   "output": {"title": body["output"]["title"], "summary": body["output"]["summary"], "text": text}}
            self.runs[run["id"]] = run
            return self.reply(201, run)
        if m := re.fullmatch(base + r"/check-runs/(\d+)", path):
            run = self.runs.get(int(m[1]))
            if run is None:
                return self.reply(404, {"message": "Not Found"})
            if self.command == "GET":
                return self.reply(200, run)
            if self.command == "PATCH":
                if run["app"]["id"] != app and not mode.get("patch_allowed"):
                    return self.reply(403, {"message": "Invalid app_id - check run can only be modified by the GitHub App that created it"})
                run["conclusion"] = body.get("conclusion", run["conclusion"])
                run["output"].update(body.get("output", {}))
                return self.reply(200, run)
        if self.command == "GET" and (m := re.fullmatch(base + r"/commits/([0-9a-f]{40})/check-runs", path)):
            name = re.search(r"check_name=([^&]+)", query)[1].replace("%2F", "/")
            found = [r for r in self.runs.values() if r["head_sha"] == m[1] and r["name"] == name]
            if only := re.search(r"app_id=(\d+)", query):
                found = [r for r in found if r["app"]["id"] == int(only[1])]
            if mode.get("unlisted"):
                found = []
            return self.reply(200, {"total_count": len(found), "check_runs": found})
        if self.command == "POST" and (m := re.fullmatch(base + r"/statuses/([0-9a-f]{40})", path)):
            who = 5856890 if mode.get("same_creator") else app
            status = {"id": 5000 + len(self.statuses), "sha": m[1], "state": body["state"], "context": body["context"],
                      "description": body["description"], "creator": {"login": f"app-{who}[bot]", "id": who, "type": "Bot"}}
            self.statuses.insert(0, status)
            return self.reply(201, status)
        if self.command == "GET" and (m := re.fullmatch(base + r"/commits/([0-9a-f]{40})/statuses", path)):
            return self.reply(200, [s for s in self.statuses if s["sha"] == m[1]])
        if self.command == "GET" and (m := re.fullmatch(base + r"/commits/([0-9a-f]{40})/status", path)):
            latest = {}
            for s in reversed(self.statuses):
                if s["sha"] == m[1]:
                    latest[s["context"]] = {"state": s["state"], "context": s["context"], "id": s["id"]}
            return self.reply(200, {"state": "pending", "statuses": list(latest.values())})
        return self.reply(404, {"message": "Not Found (fake)"})

    do_GET = do_POST = do_PATCH = handle_any


SECRET_FORMS = [form for t in Fake.apps for form in
                (t, base64.b64encode(("x-access-token:" + t).encode()).decode())]
RUN_COUNTER = [100]


def run_script(script, env, mode=None, save_to=None, known=(SHA,)):
    """Run one template script against the fake. Returns (exit code, output, summary, evidence dir)."""
    Fake.mode, Fake.runs, Fake.statuses, Fake.log, Fake.known = mode or {}, {}, [], [], set(known)
    RUN_COUNTER[0] += 1
    tmp = pathlib.Path(tempfile.mkdtemp())
    summary = tmp / "summary.md"
    summary.touch()
    full = {"PATH": os.environ["PATH"], "GITHUB_API_URL": API, "GITHUB_STEP_SUMMARY": str(summary),
            "GITHUB_SERVER_URL": "https://unused.invalid", "RUNNER_TEMP": str(tmp),
            "GITHUB_RUN_ID": str(RUN_COUNTER[0]), "GITHUB_RUN_ATTEMPT": "1", **env}
    done = subprocess.run([sys.executable, "-c", script], env=full, capture_output=True, text=True, timeout=120)
    evidence = tmp / "evidence"
    if save_to is not None:
        shutil.copytree(evidence, save_to / f"run-{full['GITHUB_RUN_ID']}-{full['GITHUB_RUN_ATTEMPT']}")
    return done.returncode, done.stdout + done.stderr, summary.read_text(encoding="utf-8"), evidence


def expect(label, result, code, phrase, test=None):
    got_code, out, summary, evidence = result
    check(got_code == code and phrase in out and phrase in summary, f"{label}: exit {code}, says {phrase!r}")
    if got_code != code or phrase not in out:
        print(out)
    kept = {p.name: p.read_bytes() for p in evidence.iterdir()}
    everything = out + summary + "".join(b.decode("utf-8", "replace") for b in kept.values())
    check(not [t for t in SECRET_FORMS if t in everything], f"{label}: no fake token, plain or base64, in the output or the evidence")
    manifest = json.loads(kept["manifest.json"])
    check(phrase.split(".")[0] in (manifest["verdict"] or ""), f"{label}: the verdict is in manifest.json")
    if test:
        missing = [f for f in REQUIRED[test] if f not in kept and f not in manifest["not_recorded"]]
        check(manifest["test"] == test and not missing, f"{label}: leaves every required {test} artifact {missing or ''}")
    return out


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    return subprocess.run(["git", "-C", str(cwd), *args], env=env, check=True, capture_output=True, text=True).stdout.strip()


def check_templates():
    global API
    scripts = {}
    for p in sorted(HERE.glob("*.yml")):
        for job_id, script in static(p).items():
            scripts[(p.name, job_id)] = script
    check(len(scripts) == 7 and len({k[0] for k in scripts}) == 6, "six templates, seven scripts")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    API = f"http://127.0.0.1:{server.server_port}"
    ctl = {"GH_TOKEN": "tok-controller", "SHA": SHA}
    store = pathlib.Path(tempfile.mkdtemp()) / "evidence"   # a stand-in for the evidence folder
    store.mkdir()

    # T1: a real local repository stands in for prefrontal.
    t1 = scripts[("identity-test-run2-t1.yml", "test")]
    with tempfile.TemporaryDirectory() as tmp:
        bare = pathlib.Path(tmp, "Joshua-Asante", "prefrontal.git")
        bare.mkdir(parents=True)
        git(bare, "init", "-q", "--bare", "-b", "main")
        work = pathlib.Path(tmp, "work")
        work.mkdir()
        git(work, "init", "-q", "-b", "main")
        git(work, "commit", "-q", "--allow-empty", "-m", "base")
        hidden = git(work, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "hidden")
        ref = "refs/prefrontal/identity-test/run2-t1"
        git(work, "push", "-q", str(bare), "main", f"{hidden}:{ref}")
        on_main = git(work, "rev-parse", "HEAD")
        env = {"GH_TOKEN": "tok-controller", "SHA": hidden, "REF": ref, "GITHUB_SERVER_URL": "file://" + tmp}
        k = (hidden, on_main)
        expect("T1 good", run_script(t1, env, save_to=store, known=k), 0, "RESULT: T1 PASS", "T1")
        expect("T1 not listed", run_script(t1, env, {"unlisted": True}, known=k), 1, "RESULT: T1 FAIL")
        expect("T1 unknown SHA accepted", run_script(t1, env, {"accept_unknown_sha": True}, known=k), 1,
               "negative control: GitHub accepted a check run on a commit that does not exist")
        early = pathlib.Path(tempfile.mkdtemp())
        out = expect("T1 create refused", run_script(t1, env, {"inject": lambda cmd, path, body, app: cmd == "POST" and (422, "Validation Failed")}, save_to=early, known=k),
                     1, "RESULT: T1 FAIL. The check run was not created: HTTP 422", "T1")
        check("not recorded (the check run on the snapshot commit was not created)" in out, "T1 create refused: says what it could not record")
        check(not [m for m in evidence_missing(early) if m.startswith(("T1", "run-"))], "T1 create refused: the FAIL run still counts as T1's evidence")
        expect("T1 unknown SHA meets a server error", run_script(t1, env, {"inject": lambda cmd, path, body, app: cmd == "POST" and body["head_sha"] not in k and (500, "Server Error")}, known=k),
               3, "INCONCLUSIVE: create-on-unknown-sha got HTTP 500")
        expect("T1 commit on a branch", run_script(t1, {**env, "SHA": on_main}, known=k), 2, "NOT RUN: precondition")
        git(work, "push", "-q", str(bare), f"{hidden}:refs/heads/also")
        expect("T1 also on a branch", run_script(t1, env, known=k), 2, "also reachable from")
        expect("T1 bad ref", run_script(t1, {**env, "REF": "refs/heads/main"}, known=k), 2, "NOT RUN: input ref")
        check(not Fake.log, "T1 bad ref: no API call was made")

    t2 = scripts[("identity-test-run2-t2.yml", "test")]
    result = run_script(t2, ctl, save_to=store)
    out = expect("T2 good", result, 0, "RESULT: T2 PASS", "T2")
    check("over-limit: REFUSED" in out, "T2 good: the over-limit text was refused")
    for case, (sha, chars, size) in T2_EXPECTED.items():
        check(f"case {case}: posting sha256 {sha}, {chars} characters, {size} bytes" in out,
              f"T2 {case} sample: sha256 {sha[:12]}..., {chars} characters, {size} bytes")
        posted = (result[3] / f"posted-{case}.txt").read_bytes()
        check(hashlib.sha256(posted).hexdigest() == sha and (result[3] / f"read-by-id-{case}.txt").read_bytes() == posted,
              f"T2 {case}: the kept posted and read-back files are those bytes")
    large = (result[3] / "posted-large.txt").read_text(encoding="utf-8")
    check(len(large) == 59990 and json.dumps(json.loads(large), sort_keys=True, separators=(",", ":"),
          ensure_ascii=False) == large, "T2 large sample: 59,990 characters and canonical")
    expect("T2 mangled", run_script(t2, ctl, {"mangle": True}), 1, 'RESULT: T2 FAIL. Cases that did not read back byte-for-byte: ["unicode", "large"]')
    expect("T2 over-limit truncated", run_script(t2, ctl, {"truncate_over": True}), 1, 'RESULT: T2 FAIL. Cases that did not read back byte-for-byte: ["over-limit"]')
    out = expect("T2 over-limit accepted intact", run_script(t2, ctl, {"accept_over": True}), 0, "RESULT: T2 PASS")
    check("over-limit: ACCEPTED INTACT" in out, "T2 over-limit accepted intact: reported as such")
    early = pathlib.Path(tempfile.mkdtemp())
    out = expect("T2 a sample is rejected", run_script(t2, ctl, {"inject": lambda cmd, path, body, app: cmd == "POST" and "ascii" in body["name"] and (422, "Validation Failed")}, save_to=early),
                 1, 'RESULT: T2 FAIL. Cases that did not read back byte-for-byte: ["ascii"]', "T2")
    check("not recorded (the ascii check run was not created (HTTP 422))" in out, "T2 a sample is rejected: says what it could not record")
    check(not [m for m in evidence_missing(early) if m.startswith(("T2", "run-"))], "T2 a sample is rejected: the FAIL run still counts as T2's evidence")
    forged = next(early.glob("*/manifest.json"))
    forged.write_text(forged.read_text().replace("RESULT: T2 FAIL", "RESULT: T2 PASS"))
    check(any("lacks" in m for m in evidence_missing(early)), "evidence check: a PASS verdict cannot excuse a missing artifact")
    expect("T2 a case meets a server error", run_script(t2, ctl, {"inject": lambda cmd, path, body, app: cmd == "POST" and "unicode" in body["name"] and (502, "Bad Gateway")}),
           3, "INCONCLUSIVE: create-unicode got HTTP 502")
    expect("T2 over-limit meets a server error", run_script(t2, ctl, {"inject": lambda cmd, path, body, app: cmd == "POST" and "over-limit" in body["name"] and (503, "Service unavailable")}),
           3, "INCONCLUSIVE: create-over-limit got HTTP 503")
    expect("T2 bad sha", run_script(t2, {**ctl, "SHA": "$(id)"}), 2, "NOT RUN: input sha")
    check(not Fake.log, "T2 bad sha: no API call was made")

    t4 = scripts[("identity-test-run2-t4.yml", "test")]
    two = {"CONTROLLER_TOKEN": "tok-controller", "SECOND_TOKEN": "tok-second", "SHA": SHA}
    out = expect("T4 refused", run_script(t4, two, save_to=store), 0, "RESULT: T4 PASS. (a) the second App's PATCH was refused with HTTP 403", "T4")
    check("look-alike left out: True" in out and "'has_creator': False" not in out and '"has_creator": false' in out,
          "T4 refused: the app_id filter and combined-status observations are printed")
    expect("T4 PATCH allowed", run_script(t4, two, {"patch_allowed": True}), 1, "(a) the second App's PATCH returned HTTP 200")
    expect("T4 app id forged", run_script(t4, two, {"forge_app": True}), 2, "NOT RUN: the second token belongs to the controller App")
    expect("T4 same status creator", run_script(t4, two, {"same_creator": True}), 1, "(c) the two statuses under the anchor context cannot be told apart by creator")
    foreign_patch = lambda cmd, path, body, app: cmd == "PATCH" and app == 4242 and (body or {}).get("conclusion") == "success"
    expect("T4 PATCH meets a server error", run_script(t4, two, {"inject": lambda *a: foreign_patch(*a) and (503, "Service unavailable")}, save_to=store),
           3, "INCONCLUSIVE: patch-target-as-second-app got HTTP 503")
    expect("T4 PATCH meets a rate limit", run_script(t4, two, {"inject": lambda *a: foreign_patch(*a) and (403, "You have exceeded a secondary rate limit", ("retry-after", "60"))}),
           3, "INCONCLUSIVE: patch-target-as-second-app got HTTP 403")
    expect("T4 PATCH meets a 403 with no quota left", run_script(t4, two, {"inject": lambda *a: foreign_patch(*a) and (403, "Forbidden", ("x-ratelimit-remaining", "0"))}),
           3, "INCONCLUSIVE: patch-target-as-second-app got HTTP 403")
    expect("T4 second App cannot see the target", run_script(t4, two, {"inject": lambda cmd, path, body, app: app == 4242 and path.endswith("/check-runs/1000") and (404, "Not Found")}),
           3, "INCONCLUSIVE: the second App cannot read the target")
    state = {"attempted": False}
    def dies_after_attempt(cmd, path, body, app):
        if foreign_patch(cmd, path, body, app):
            state["attempted"] = True
        elif state["attempted"] and cmd == "PATCH" and app == 4242:
            return (404, "Not Found")
    expect("T4 control fails after the attempt", run_script(t4, two, {"inject": dies_after_attempt}),
           3, "INCONCLUSIVE: the control no longer succeeds")
    expect("T4 bad credentials", run_script(t4, {**two, "SECOND_TOKEN": "tok-unknown"}), 3, "INCONCLUSIVE: create-control got HTTP 401")
    expect("T4 same App twice", run_script(t4, {**two, "SECOND_TOKEN": "tok-controller"}), 2, "NOT RUN: the second token belongs to the controller App")

    t5 = scripts[("identity-test-run2-t5.yml", "test")]
    def t5_run(sha, conclusion, poster="controller", **kw):
        env = {"CONTROLLER_TOKEN": "tok-controller" if poster == "controller" else "",
               "SECOND_TOKEN": "tok-second" if poster == "second-app" else "",
               "SHA": sha, "CONCLUSION": conclusion, "POSTER": poster}
        return run_script(t5, env, known=(sha,), **kw)
    steps = [("a", "failure"), ("a", "success"), ("b", "success"), ("b", "failure"), ("c", "neutral"), ("d", "skipped")]
    for letter, conclusion in steps:
        expect(f"T5 {conclusion} on {letter}", t5_run(letter * 40, conclusion, save_to=store), 0, "T5 STEP POSTED", "T5")
    check([r["name"] for r in Fake.runs.values()] == ["prefrontal/receipt/identity-test-run2-not-a-receipt"], "T5: the check name")
    expect("T5 forgery by the second App", t5_run("e" * 40, "success", "second-app", save_to=store), 0, "T5 STEP POSTED (success, by second-app)", "T5")
    expect("T5 second App's run reads as the controller's", t5_run("e" * 40, "success", "second-app", mode={"forge_app": True}), 1, "T5 STEP INVALID")
    expect("T5 meets a rate limit", t5_run(SHA, "success", mode={"inject": lambda cmd, *a: cmd == "POST" and (429, "Too many requests")}), 3, "INCONCLUSIVE: create got HTTP 429")
    expect("T5 bad conclusion", t5_run(SHA, "stale"), 2, "NOT RUN: input conclusion")
    expect("T5 no token for the poster", t5_run(SHA, "success", "bogus"), 2, "NOT RUN: input poster")

    for job_id, token, label in [("as_dispatch_app", "tok-dispatch", "dispatch-app"), ("as_workflow_token", "tok-workflow", "workflow-token")]:
        snd = scripts[("identity-test-run2-t3-sender.yml", job_id)]
        env = {"GH_TOKEN": token, "APP_SLUG": "x", "BRANCH": "main", "LABEL": label}
        expect(f"T3 sender {label}", run_script(snd, env, save_to=store), 0, f"T3 SENT ({label})", f"T3-sender-{label}")
        check(Fake.log == [("POST", "/repos/Joshua-Asante/prefrontal-controller/actions/workflows/identity-test-run2-t3-actor-log.yml/dispatches", Fake.apps[token])],
              f"T3 sender {label}: one dispatch call, to the actor log")
        expect(f"T3 sender {label} meets a server error", run_script(snd, env, {"inject": lambda *a: (500, "Server Error")}), 3, "INCONCLUSIVE: dispatch got HTTP 500")
        expect(f"T3 sender {label} refused", run_script(snd, {**env, "GH_TOKEN": "tok-second"}), 1, "T3 NOT SENT")
    log = scripts[("identity-test-run2-t3-actor-log.yml", "test")]
    who = {"ACTOR": "some-app[bot]", "TRIGGERING_ACTOR": "some-app[bot]", "LABEL": "dispatch-app", "GITHUB_RUN_ID": "900", "RUN_ATTEMPT": "1"}
    out = expect("T3 actor log, App dispatch", run_script(log, who, save_to=store), 0, "T3 OBSERVATION RECORDED: dispatch-app, attempt 1", "T3-actor-log")
    check('github.actor = "some-app[bot]"' in out, "T3 actor log: the value is printed as a JSON string")
    check(not Fake.log, "T3 actor log: no API call")
    expect("T3 actor log, re-run", run_script(log, {**who, "TRIGGERING_ACTOR": "Someone", "GITHUB_RUN_ATTEMPT": "2", "RUN_ATTEMPT": "2"}, save_to=store), 0, "T3 OBSERVATION RECORDED: dispatch-app, attempt 2")
    for label in ("joshua-direct", "workflow-token"):
        expect(f"T3 actor log, {label}", run_script(log, {**who, "ACTOR": "x", "LABEL": label, "GITHUB_RUN_ID": "9" + str(len(label))}, save_to=store), 0, f"T3 OBSERVATION RECORDED: {label}")
    expect("T3 actor log, hostile label", run_script(log, {**who, "LABEL": "::error::x"}), 2, "NOT RUN: input label")
    expect("T3 actor log, empty actor", run_script(log, {**who, "ACTOR": ""}), 1, "T3 OBSERVATION EMPTY")

    # The evidence check itself, on the files the fake runs just left.
    missing = evidence_missing(store)
    check(sum(json.loads(m.read_text())["test"] == "T4" for m in store.glob("*/manifest.json")) == 2,
          "evidence check: the store holds a T4 result and an INCONCLUSIVE T4 run")
    check(sorted(missing) == sorted(f"operator/{f}" for files in OPERATOR.values() for f in files),
          f"evidence check: with every run kept, only the operator's files are missing ({len(missing)})")
    (store / "operator").mkdir()
    for files in OPERATOR.values():
        for f in files:
            (store / "operator" / f).write_text("x")
    check(evidence_missing(store) == [], "evidence check: complete once the operator's files exist")
    victim = next(d for d in store.iterdir() if (d / "combined-status.response.body").exists())
    (victim / "patch-target-as-second-app.response.body").write_text("edited")
    check(any("does not match its manifest" in m for m in evidence_missing(store)), "evidence check: an edited file is reported")
    shutil.rmtree(victim)
    check(any(m.startswith("T4:") for m in evidence_missing(store)),
          "evidence check: with the T4 result gone, the INCONCLUSIVE run does not count as one")

    print(f"\n{len(failures)} wrong" if failures else "\nall checks ok")
    return 1 if failures else 0


# ------------------------------------------------------------------ the evidence folder
def evidence_missing(root):
    """Every required artifact that is absent or altered under `root`. Empty means complete."""
    missing, runs = [], []
    for manifest_path in sorted(root.glob("*/manifest.json")) if root.is_dir() else []:
        folder = manifest_path.parent
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        intact = True
        for name, digest in manifest["files"].items():
            f = folder / name
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
                missing.append(f"{folder.name}/{name}: absent or does not match its manifest")
                intact = False
        # A FAIL run may state which artifacts it could not produce, because the step they
        # depend on is what failed. No other verdict may leave a listed artifact out.
        excused = manifest.get("not_recorded", {}) if " FAIL" in (manifest["verdict"] or "") else {}
        absent = [n for n in REQUIRED.get(manifest["test"], []) if n not in manifest["files"] and n not in excused]
        if (manifest["verdict"] or "").startswith(("INCONCLUSIVE", "NOT RUN")):
            continue    # kept for the record; it stopped early and is never counted as a run
        if absent:
            missing.append(f"{folder.name}: lacks {absent}")
        elif intact:
            runs.append(manifest)

    def have(test, **want):
        def ok(m):
            return m["test"] == test and all(
                (m["inputs"].get(k) == v) if k in ("label", "conclusion", "poster") else
                (m["run"]["GITHUB_RUN_ATTEMPT"] == v) if k == "attempt" else
                ((m["verdict"] or "").startswith(v)) for k, v in want.items())
        return [m for m in runs if ok(m)]

    def need(found, what):
        if not found:
            missing.append(what)

    need(have("T1", verdict="RESULT: T1 "), "T1: a run that ended with a RESULT line")
    need(have("T2", verdict="RESULT: T2 "), "T2: a run that ended with a RESULT line")
    need(have("T4", verdict="RESULT: T4 "), "T4: a run that ended with a RESULT line")
    for label in ("dispatch-app", "workflow-token"):
        need(have(f"T3-sender-{label}"), f"T3: the sender's run as {label}")
    first = have("T3-actor-log", label="dispatch-app", attempt="1")
    need(first, "T3 observation A: the actor log dispatched by the dispatch App, attempt 1")
    need([m for m in have("T3-actor-log", label="dispatch-app", attempt="2")
          if any(m["run"]["GITHUB_RUN_ID"] == f["run"]["GITHUB_RUN_ID"] for f in first)],
         "T3 observation B: attempt 2 of that same run (Joshua's re-run)")
    need(have("T3-actor-log", label="joshua-direct"), "T3 observation C: the actor log dispatched by Joshua")
    need(have("T3-actor-log", label="workflow-token")
         or [m for m in have("T3-sender-workflow-token") if (m["verdict"] or "").startswith("T3 NOT SENT")],
         "T3 observation D: the actor log dispatched with the workflow's own token, or the sender's refusal")
    posted = sorted(have("T5", verdict="T5 STEP POSTED"), key=lambda m: int(m["run"]["GITHUB_RUN_ID"]))
    by_sha = {}
    for m in posted:
        by_sha.setdefault(m["inputs"]["sha"], []).append((m["inputs"]["poster"], m["inputs"]["conclusion"]))
    sequences = list(by_sha.values())
    for want, what in [
        ([("controller", "failure"), ("controller", "success")], "T5 O1 and O2: failure then success on one commit"),
        ([("controller", "success"), ("controller", "failure")], "T5 O3 and O4: success then failure on one commit"),
        ([("controller", "neutral")], "T5 O5: neutral alone on a commit"),
        ([("controller", "skipped")], "T5 O6: skipped alone on a commit"),
        ([("second-app", "success")], "T5 O10: success posted by the second App alone on a commit"),
    ]:
        need(want in sequences, what)
    for test, files in OPERATOR.items():
        for f in files:
            if not (root / "operator" / f).is_file():
                missing.append(f"operator/{f}")
    return missing


def check_evidence():
    root = HERE / "evidence"
    missing = evidence_missing(root)
    for m in missing:
        print("MISSING " + m)
    if missing:
        print(f"\ncontroller handoff: LOCKED. {len(missing)} required artifacts are missing or altered under {root}")
        return 1
    print("every listed artifact exists and matches its manifest. This says the evidence is complete, "
          "not what it shows; the results still need reading and review.")
    return 0


if __name__ == "__main__":
    sys.exit(check_evidence() if sys.argv[1:] == ["--evidence"] else check_templates())
