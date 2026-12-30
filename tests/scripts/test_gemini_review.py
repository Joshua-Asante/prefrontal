import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts import gemini_review as review

ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40
MODEL = "gemini-4-neon"
REPORT = '{"verdict":"FINDINGS","review":"foo.py:1 loses data. Keep the old value."}'


def response(text=REPORT, finish="STOP", model=MODEL):
    return {"modelVersion": model, "candidates": [{
        "finishReason": finish, "content": {"parts": [{"text": text}]}
    }]}


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "ignored")
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "outputs"))
    monkeypatch.setenv("REQUEST", "/gemini review error handling")
    (tmp_path / "pr.json").write_text(json.dumps({"headRefOid": SHA, "title": "Example"}))
    (tmp_path / "changes.diff").write_text("diff --git a/foo.py b/foo.py\n+untrusted")
    client = Mock()
    monkeypatch.setattr(review.http.client, "HTTPSConnection", client)
    reply = client.return_value.getresponse.return_value
    reply.status = 200
    reply.read.return_value = json.dumps(response()).encode()
    return tmp_path, client, reply


def test_one_neon_request_without_tools(job):
    directory, client, _ = job
    assert review.main(directory) == 0
    client.assert_called_once_with("generativelanguage.googleapis.com", timeout=180)
    request = client.return_value.request
    request.assert_called_once()
    args, kwargs = request.call_args
    assert args == ("POST", "/v1beta/models/gemini-4-neon:generateContent")
    assert kwargs["headers"]["x-goog-api-key"] == "test-key"
    payload = json.loads(kwargs["body"])
    assert "tools" not in payload
    assert "test-key" not in str(payload)
    for word in ("untrusted", "Example", SHA, "error handling"):
        assert word in str(payload["contents"])
    report = (directory / "review.md").read_text()
    assert SHA in report and "foo.py:1" in report and "FINDINGS" in report


@pytest.mark.parametrize("data", [
    {"response": "", "warnings": ["Maximum session turns exceeded"], "stats": {"calls": 107}},
    {}, {"modelVersion": MODEL, "candidates": []},
    response(""), response(" \n"), response('{"verdict":"PASS","review":"  "}'),
    response('{"response":"","stats":{}}'), response(finish="MAX_TOKENS"),
    response(model="other"), response("raw diagnostic"),
    {"modelVersion": MODEL, "candidates": [{"finishReason": "STOP", "content": {
        "parts": [{"thought": True, "text": REPORT}]}}]},
])
def test_incomplete_or_wrong_result_never_published(job, data, capsys):
    directory, client, reply = job
    reply.read.return_value = json.dumps(data).encode()
    assert review.main(directory) == 1
    client.return_value.request.assert_called_once()
    assert not (directory / "review.md").exists()
    reason = (directory / "outputs").read_text()
    assert reason.startswith("reason=") and "review" in reason
    if data == response(""):
        assert "empty" in reason
    assert "raw diagnostic" not in reason + capsys.readouterr().out


@pytest.mark.parametrize("status", [302, 404, 429, 503])
def test_no_retry_redirect_or_fallback(job, status):
    directory, client, reply = job
    reply.status = status
    assert review.main(directory) == 1
    client.return_value.request.assert_called_once()
    assert str(status) in (directory / "outputs").read_text()
    assert not (directory / "review.md").exists()


@pytest.mark.parametrize("diff", [" ", "x" * 300001], ids=["blank", "oversized"])
def test_invalid_diff_fails_before_generation(job, diff):
    directory, client, _ = job
    (directory / "changes.diff").write_text(diff)
    assert review.main(directory) == 1
    client.assert_not_called()


def test_workflow_acknowledges_owner_and_isolates_credentials():
    workflow = (ROOT / ".github/workflows/gemini.yml").read_text()
    guard, steps = workflow.split("    steps:")
    assert "github.event.issue.pull_request &&" in guard
    assert "github.event.comment.author_association == 'OWNER' &&" in guard.split("jobs:")[1]
    assert "github.event.comment.id" in steps and "issues/comments/$COMMENT_ID/reactions" in steps
    assert steps.index("content=eyes") < steps.index("actions/checkout@")
    assert "persist-credentials: false" in steps and "ref:" not in steps
    assert "GEMINI_MODEL" not in steps and "run-gemini-cli" not in steps
    generate = next(step for step in steps.split("      - name:") if "gemini_review.py" in step)
    assert "secrets.GEMINI_API_KEY" in generate and "github.token" not in generate
    assert '--body-file "$RUNNER_TEMP/review.md"' in steps
    assert "failure()" in steps and "steps.review.outputs.reason" in steps
