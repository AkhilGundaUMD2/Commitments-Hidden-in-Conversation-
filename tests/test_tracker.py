"""The tracker's design: the model only proposes operations; code validates each one, stores
every version in SQLite, and rejects bad operations with a logged reason (src/tracker.py)."""
import pytest

from src.match import norm
from src.tracker import Store, apply_op, run_doc_tracker, windows

LINE1 = "Project Manager: I'll send the minutes after the meeting."
LINE2 = "Project Manager: Actually I'll send the minutes by Friday instead."
LINE3 = "Marketing: Did you send the minutes? Project Manager: Yes, I sent them this morning."
MEETING = norm("\n".join([LINE1, LINE2, LINE3]))
REC = {"owner": "Project Manager", "action": "send", "object": "the minutes",
       "commitment_force": "firm_commitment", "status": "active"}


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "t.sqlite", "DOC")
    yield s
    s.db.close()


def op(store, o, line):
    """Apply one operation as if `line` were the NEW lines of the current window."""
    return apply_op(store, o, store.latest(), "M1", 1, norm(line), MEETING, 90)


def create(store):
    return op(store, {"op": "create", "record": REC, "evidence": ["I'll send the minutes after the meeting"]}, LINE1)


def test_create_is_stored(store):
    assert create(store) == (True, None, "C001")
    cur = store.latest()
    assert list(cur) == ["C001"] and cur["C001"]["version"] == 1


@pytest.mark.parametrize("o,reason", [
    ({"op": "explode"}, "unknown operation"),
    ({"op": "create", "record": REC}, "no evidence"),
    ({"op": "create", "record": REC, "evidence": ["the council approved the parks budget"]},
     "evidence not found in the transcript"),
    ({"op": "create", "record": REC, "evidence": ["Yes, I sent them this morning"]},
     "evidence not in the new lines"),                       # real quote, but from a later window
    ({"op": "create", "record": {**REC, "status": "revised"}, "evidence": ["I'll send the minutes after the meeting"]},
     "status 'revised' is set by the program"),
])
def test_bad_operations_are_rejected_with_a_reason(store, o, reason):
    assert op(store, o, LINE1) == (False, reason, o.get("id"))
    assert store.latest() == {}                              # nothing stored


def test_schema_violation_is_rejected(store):
    o = {"op": "create", "record": {**REC, "commitment_force": "promise"},
         "evidence": ["I'll send the minutes after the meeting"]}
    ok, reason, _ = op(store, o, LINE1)
    assert not ok and reason.startswith("schema")


def test_revise_adds_a_version_and_never_overwrites(store):
    create(store)
    ok, _, cid = op(store, {"op": "revise", "id": "C001", "changes": {"deadline": "Friday"},
                            "evidence": ["I'll send the minutes by Friday instead"]}, LINE2)
    assert ok and cid == "C001"
    cur = store.latest()["C001"]
    assert cur["version"] == 2 and cur["deadline"] == "Friday" and cur["revision_of"] == "C001-v1"
    exported = store.export()
    assert [(r["version"], r["status"]) for r in exported] == [(1, "revised"), (2, "active")]


@pytest.mark.parametrize("o,reason", [
    ({"op": "revise", "id": "C001", "evidence": ["I'll send the minutes by Friday instead"]}, "revise without changes"),
    ({"op": "revise", "id": "C001", "changes": {"owner": "Project Manager"},
      "evidence": ["I'll send the minutes by Friday instead"]}, "no change"),
    ({"op": "revise", "id": "C001", "changes": {"uid": "M9"},
      "evidence": ["I'll send the minutes by Friday instead"]}, "cannot change ['uid']"),
    ({"op": "complete", "id": "C042", "evidence": ["I'll send the minutes by Friday instead"]}, "unknown id"),
])
def test_bad_updates_are_rejected(store, o, reason):
    create(store)
    ok, got, _ = op(store, o, LINE2)
    assert not ok and got == reason
    assert store.latest()["C001"]["version"] == 1


def test_complete_then_complete_again(store):
    create(store)
    o = {"op": "complete", "id": "C001", "evidence": ["Yes, I sent them this morning"]}
    assert op(store, o, LINE3)[0]
    assert store.latest()["C001"]["status"] == "completed"
    assert op(store, o, LINE3) == (False, "already completed", "C001")


def test_cancelled_commitments_cannot_be_revised(store):
    create(store)
    assert op(store, {"op": "cancel", "id": "C001", "evidence": ["I'll send the minutes by Friday instead"]}, LINE2)[0]
    o = {"op": "revise", "id": "C001", "changes": {"deadline": "Monday"}, "evidence": ["Yes, I sent them this morning"]}
    assert op(store, o, LINE3) == (False, "target was cancelled", "C001")


def test_windows_cover_every_line_once_in_order():
    lines = [f"Speaker {i % 3}: " + " ".join(f"w{i}_{j}" for j in range(30)) for i in range(40)]
    text = "\n".join(lines)
    ws = windows(text, size=100, context=40)
    new = [l for _, n in ws for l in n]
    assert new == lines                                       # nothing lost, nothing repeated
    assert all(sum(len(l.split()) for l in n) <= 100 for _, n in ws)
    assert all(sum(len(l.split()) for l in c) <= 40 for c, _ in ws)


class ScriptedModel:
    """Returns prepared outputs in order: stands in for the LLM."""
    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def __call__(self, unit, messages):
        self.calls.append(unit)
        return self.outputs.pop(0)


def test_unparseable_window_is_retried_then_skipped(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    doc = {"name": "DOC", "corpus": "ami", "uids": ["M1"]}
    text = "\n".join([LINE1, LINE2, LINE3])
    model = ScriptedModel(["sorry, I can't", "still not JSON"])
    cfg = {"tracker_window_words": 1000, "tracker_context_words": 0, "grounding_threshold": 90}
    out = run_doc_tracker(doc, {"M1": text}, {"M1": norm(text)}, model, cfg, raw)
    assert model.calls == ["DOC#w1", "DOC#w1.retry"]          # one retry, then the window is skipped
    assert out["records"] == [] and out["units"][0]["parse_failed_windows"] == 1
    assert (tmp_path / "tracker" / "DOC.sqlite").exists()
