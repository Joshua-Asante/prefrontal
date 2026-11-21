"""Local checks for the identity test run 2 workflow templates in this folder.

Run from anywhere: python docs/setup/identity-test-run-2/check_templates.py

Part 1 reads each template as text and YAML and checks the rules the templates were written
to. Part 2 runs each template's script against a small fake of GitHub's REST API on
localhost, with fake tokens, including the cases where the test must report FAIL or NOT RUN.

This does NOT run a workflow and does NOT talk to GitHub. The fake answers the way this
file's author expects GitHub to answer, so part 2 checks the scripts' logic and their
verdicts, never GitHub's behaviour. Standard library plus PyYAML; needs git for T1.
"""
import base64, http.server, json, os, pathlib, re, subprocess, sys, tempfile, threading

import yaml

HERE = pathlib.Path(__file__).resolve().parent
PIN = "actions/create-github-app-token@f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc"
ALLOWED_TOKEN_INPUTS = {"app-id", "private-key", "owner", "repositories", "permission-statuses",
                        "permission-checks", "permission-contents", "permission-actions"}
ALLOWED_NAMES = {"vars.CONTROLLER_APP_ID", "secrets.CONTROLLER_APP_PRIVATE_KEY", "vars.T4_SECOND_APP_ID",
                 "secrets.T4_SECOND_APP_PRIVATE_KEY", "vars.T3_DISPATCH_APP_ID", "secrets.T3_DISPATCH_APP_PRIVATE_KEY"}
SHA = "ab" * 20
# The T2 sample is fixed, so these are the values a real run must print. README.md quotes them.
T2_EXPECTED = {
    "ascii": ("c9332fbf6d4510526311b323ba29cb74c179ae2a447b38ab5906febeff73e3e2", 1968, 1968),
    "unicode": ("45e41ab9674373a145930fcdd84bf86798af1ddbea93fb7ce40753aab6a0b6eb", 2072, 2096),
    "large": ("3de5988532ad59bd0d312e238b61458a5be03451ac9fd84cd929a83fa1f04405", 59990, 60014),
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
    check(list(doc["jobs"]) == ["test"], f"{n}: one job")
    job = doc["jobs"]["test"]
    check(job["runs-on"] == "ubuntu-24.04" and isinstance(job["timeout-minutes"], int), f"{n}: runner and timeout")
    check("permissions" not in job and "environment" not in job, f"{n}: the job adds no permissions")
    for step in job["steps"]:
        if "uses" in step:
            check(step["uses"] == PIN, f"{n}: the only action is the pinned token action")
            w = step["with"]
            check(set(w) <= ALLOWED_TOKEN_INPUTS and w["owner"] == "Joshua-Asante"
                  and w["repositories"] in ("prefrontal", "prefrontal-controller")
                  and any(k.startswith("permission-") for k in w), f"{n}: token step {step['id']} is scoped")
        else:
            check("${{" not in step["run"], f"{n}: no expression inside run")
            check(step["shell"] == "python3 {0}", f"{n}: run step uses python3")
            compile(step["run"], n, "exec")
    names = set(re.findall(r"\b((?:secrets|vars)\.[A-Za-z0-9_]+)", text))
    check(names <= ALLOWED_NAMES, f"{n}: only the named secrets and variables ({sorted(names)})")
    check(not re.search(r"\b(secrets|vars)\.", "".join(s.get("run", "") for s in job["steps"])),
          f"{n}: no secret or variable reference in a script")
    return job["steps"][-1]["run"]


# ------------------------------------------------------------------ part 2: fake GitHub
class Fake(http.server.BaseHTTPRequestHandler):
    apps = {"tok-controller": 5856890, "tok-second": 4242, "tok-dispatch": 7}
    mode = {}          # switches for the negative cases
    runs = {}
    log = []

    def log_message(self, *a):
        pass

    def reply(self, status, obj=None):
        body = b"" if obj is None else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_any(self):
        app = self.apps.get(self.headers.get("Authorization", "").removeprefix("Bearer "))
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else None
        path, _, query = self.path.partition("?")
        Fake.log.append((self.command, path, app))
        if app is None:
            return self.reply(401, {"message": "Bad credentials"})
        if m := re.fullmatch(r"/repos/Joshua-Asante/prefrontal-controller/actions/workflows/([^/]+)/dispatches", path):
            return self.reply(204 if app == 7 and self.command == "POST" else 403)
        base = "/repos/Joshua-Asante/prefrontal"
        if self.command == "POST" and path == base + "/check-runs":
            run = {"id": 1000 + len(self.runs), "name": body["name"], "head_sha": body["head_sha"],
                   "status": "completed", "conclusion": body["conclusion"], "completed_at": "2026-11-21T00:00:00Z",
                   "app": {"id": app}, "check_suite": {"id": 1},
                   "output": {"title": body["output"]["title"], "summary": body["output"]["summary"],
                              "text": body["output"].get("text")}}
            if self.mode.get("mangle") and run["output"]["text"]:
                run["output"]["text"] = run["output"]["text"].replace("\U0001f9ea", "?")
            self.runs[run["id"]] = run
            return self.reply(201, run)
        if m := re.fullmatch(base + r"/check-runs/(\d+)", path):
            run = self.runs.get(int(m[1]))
            if run is None:
                return self.reply(404, {"message": "Not Found"})
            if self.command == "GET":
                return self.reply(200, run)
            if self.command == "PATCH":
                if run["app"]["id"] != app and not self.mode.get("patch_allowed"):
                    return self.reply(403, {"message": "Invalid app_id - check run can only be modified by the GitHub App that created it"})
                run["conclusion"] = body.get("conclusion", run["conclusion"])
                run["output"].update(body.get("output", {}))
                return self.reply(200, run)
        if self.command == "GET" and (m := re.fullmatch(base + r"/commits/([0-9a-f]{40})/check-runs", path)):
            name = re.search(r"check_name=([^&]+)", query)[1].replace("%2F", "/")
            found = [r for r in self.runs.values() if r["head_sha"] == m[1] and r["name"] == name]
            if self.mode.get("unlisted"):
                found = []
            return self.reply(200, {"total_count": len(found), "check_runs": found})
        return self.reply(404, {"message": "Not Found (fake)"})

    do_GET = do_POST = do_PATCH = handle_any


SECRET_FORMS = [form for t in Fake.apps for form in
                (t, base64.b64encode(("x-access-token:" + t).encode()).decode())]


def run_script(script, env, mode=None):
    Fake.mode, Fake.runs, Fake.log = mode or {}, {}, []
    with tempfile.TemporaryDirectory() as tmp:
        summary = pathlib.Path(tmp, "summary.md")
        summary.touch()
        full = {"PATH": os.environ["PATH"], "GITHUB_API_URL": API, "GITHUB_STEP_SUMMARY": str(summary),
                "GITHUB_SERVER_URL": "https://unused.invalid", **env}
        done = subprocess.run([sys.executable, "-c", script], env=full, capture_output=True, text=True, timeout=120)
        return done.returncode, done.stdout + done.stderr, summary.read_text(encoding="utf-8")


def expect(label, result, code, phrase):
    got_code, out, summary = result
    check(got_code == code and phrase in out and phrase in summary, f"{label}: exit {code}, says {phrase!r}")
    if got_code != code or phrase not in out:
        print(out)
    leaked = [t for t in SECRET_FORMS if t in out or t in summary]
    check(not leaked, f"{label}: no fake token, plain or base64, in the output")
    return out


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    return subprocess.run(["git", "-C", str(cwd), *args], env=env, check=True, capture_output=True, text=True).stdout.strip()


def main():
    global API
    scripts = {p.name: static(p) for p in sorted(HERE.glob("*.yml"))}
    check(len(scripts) == 6, "six templates found")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    API = f"http://127.0.0.1:{server.server_port}"
    ctl = {"GH_TOKEN": "tok-controller", "SHA": SHA}

    # T1: a real local repository stands in for prefrontal.
    t1 = scripts["identity-test-run2-t1.yml"]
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
        expect("T1 good", run_script(t1, env), 0, "RESULT: T1 PASS")
        expect("T1 not listed", run_script(t1, env, {"unlisted": True}), 1, "RESULT: T1 FAIL")
        expect("T1 commit on a branch", run_script(t1, {**env, "SHA": on_main}), 2, "NOT RUN: precondition")
        git(work, "push", "-q", str(bare), f"{hidden}:refs/heads/also")
        expect("T1 also on a branch", run_script(t1, env), 2, "also reachable from")
        expect("T1 bad ref", run_script(t1, {**env, "REF": "refs/heads/main"}), 2, "NOT RUN: input ref")
        check(not Fake.log, "T1 bad ref: no API call was made")

    t2 = scripts["identity-test-run2-t2.yml"]
    out = expect("T2 good", run_script(t2, ctl), 0, "RESULT: T2 PASS")
    for case, (sha, chars, size) in T2_EXPECTED.items():
        check(f"case {case}: posting sha256 {sha}, {chars} characters, {size} bytes" in out,
              f"T2 {case} sample: sha256 {sha[:12]}..., {chars} characters, {size} bytes")
    large = next(r for r in Fake.runs.values() if r["name"].endswith("t2-large"))["output"]["text"]
    check(len(large) == 59990 and json.dumps(json.loads(large), sort_keys=True, separators=(",", ":"),
          ensure_ascii=False) == large, "T2 large sample: 59,990 characters and canonical")
    expect("T2 mangled", run_script(t2, ctl, {"mangle": True}), 1, 'RESULT: T2 FAIL. Cases that did not read back byte-for-byte: ["unicode", "large"]')
    expect("T2 bad sha", run_script(t2, {**ctl, "SHA": "$(id)"}), 2, "NOT RUN: input sha")
    check(not Fake.log, "T2 bad sha: no API call was made")

    t4 = scripts["identity-test-run2-t4.yml"]
    two = {"CONTROLLER_TOKEN": "tok-controller", "SECOND_TOKEN": "tok-second", "SHA": SHA}
    expect("T4 refused", run_script(t4, two), 0, "RESULT: T4 PASS. The second App's PATCH was refused with HTTP 403")
    expect("T4 allowed", run_script(t4, two, {"patch_allowed": True}), 1, "RESULT: T4 FAIL. The second App's PATCH returned HTTP 200")
    expect("T4 same App twice", run_script(t4, {**two, "SECOND_TOKEN": "tok-controller"}), 2, "NOT RUN: the second token belongs to the controller App")

    t5 = scripts["identity-test-run2-t5.yml"]
    expect("T5 failure", run_script(t5, {**ctl, "CONCLUSION": "failure"}), 0, "T5 STEP POSTED")
    check([r["name"] for r in Fake.runs.values()] == ["prefrontal/receipt/identity-test-run2-not-a-receipt"], "T5: the check name")
    expect("T5 bad conclusion", run_script(t5, {**ctl, "CONCLUSION": "stale"}), 2, "NOT RUN: input conclusion")

    snd = scripts["identity-test-run2-t3-sender.yml"]
    expect("T3 sender", run_script(snd, {"GH_TOKEN": "tok-dispatch", "APP_SLUG": "x", "BRANCH": "main"}), 0, "HTTP 204")
    check(Fake.log == [("POST", "/repos/Joshua-Asante/prefrontal-controller/actions/workflows/identity-test-run2-t3-actor-log.yml/dispatches", 7)], "T3 sender: one dispatch call, to the actor log")
    expect("T3 sender refused", run_script(snd, {"GH_TOKEN": "tok-second", "APP_SLUG": "x", "BRANCH": "main"}), 1, "T3 NOT SENT")
    log = scripts["identity-test-run2-t3-actor-log.yml"]
    expect("T3 actor log", run_script(log, {"ACTOR": "some-app[bot]", "TRIGGERING_ACTOR": "Someone"}), 0, 'github.actor = "some-app[bot]"')
    check(not Fake.log, "T3 actor log: no API call")

    print(f"\n{len(failures)} wrong" if failures else "\nall checks ok")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
