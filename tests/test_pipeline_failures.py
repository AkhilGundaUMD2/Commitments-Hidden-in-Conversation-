"""How the pipeline handles failures: unparseable model output, evidence in the wrong meeting,
API errors, and the cost cap. No network: the HTTP call is replaced by a fake."""
import io
import json
import urllib.error

import pytest

import src.model as model_mod
from src.match import norm
from src.model import BudgetExceeded, OpenRouterModel, _Logged
from src.run import call_and_parse, place

VALID = json.dumps([{"commitment_id": "C001", "owner": "Marketing", "action": "send", "object": "report",
                     "commitment_force": "intention", "status": "active", "evidence": "I'll send the report"}])


class ScriptedModel:
    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def __call__(self, unit, messages):
        self.calls.append(unit)
        return self.outputs.pop(0)


def test_parse_failure_is_retried_once(tmp_path):
    m = ScriptedModel(["I could not find anything.", VALID])
    preds, invalid, failed, retried = call_and_parse(m, "DOC", [{"role": "user", "content": "x"}], tmp_path)
    assert len(preds) == 1 and not failed and retried
    assert m.calls == ["DOC", "DOC.retry"]
    assert (tmp_path / "DOC.txt").exists() and (tmp_path / "DOC.retry.txt").exists()   # raw outputs kept


def test_parse_failure_after_retry_is_recorded_not_raised(tmp_path):
    m = ScriptedModel(["nope", "still nope"])
    assert call_and_parse(m, "DOC", [], tmp_path) == ([], [], True, True)


def test_prediction_is_placed_in_the_meeting_its_evidence_comes_from(rec):
    tnorm = {"ES2006a": norm("Marketing: we should look at trends."),
             "ES2006b": norm("Project Manager: I'll send the minutes after the meeting.")}
    p = rec(uid="ES2006a")                                    # model said meeting a; quote is from b
    assert place(p, ["ES2006a", "ES2006b"], tnorm, 90) is True
    assert p.uid == "ES2006b"


def test_budget_cap_stops_the_run():
    m = _Logged({"max_cost": 0.01})
    m.calls = [{"cost": 0.006}]
    m._check_budget()                                         # under the cap: fine
    m.calls.append({"cost": 0.006})
    with pytest.raises(BudgetExceeded):
        m._check_budget()


def test_missing_api_key_fails_clearly(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        OpenRouterModel({"model": "openrouter/x"})


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(codes):
    """urlopen that fails with each HTTP code in turn, then succeeds."""
    codes = list(codes)

    def urlopen(req, timeout=None):
        if codes:
            raise urllib.error.HTTPError(req.full_url, codes.pop(0), "error", None, None)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": "[]"}}]}).encode())
    return urlopen


@pytest.fixture
def model(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    monkeypatch.setattr(model_mod.time, "sleep", lambda s: None)
    return OpenRouterModel({"model": "openrouter/x"})


def test_transient_api_errors_are_retried(model, monkeypatch):
    monkeypatch.setattr(model_mod.urllib.request, "urlopen", fake_urlopen([429, 503]))
    assert model.post({})["choices"][0]["message"]["content"] == "[]"


def test_permanent_api_errors_fail_fast(model, monkeypatch):
    monkeypatch.setattr(model_mod.urllib.request, "urlopen", fake_urlopen([400]))
    with pytest.raises(RuntimeError, match="HTTP 400"):
        model.post({})


def test_retries_are_limited(model, monkeypatch):
    monkeypatch.setattr(model_mod.urllib.request, "urlopen", fake_urlopen([503] * 5))
    with pytest.raises(RuntimeError, match="HTTP 503"):
        model.post({}, tries=5)
