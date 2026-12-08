"""Scoring of one document (src/score.py): per-meeting matching, revision links across
meetings, and unsupported evidence."""
import pytest
import yaml

from src.match import norm
from src.score import MATCHERS, score_doc
from tests.conftest import make

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
DOC = {"name": "S", "corpus": "ami", "uids": ["M1", "M2"]}
Q1, Q2 = "I'll send the minutes after the meeting", "I sent the minutes this morning"
TNORM = {"M1": norm(f"Project Manager: {Q1}."), "M2": norm(f"Project Manager: {Q2}.")}


def series():
    """A commitment made in meeting 1 and completed in meeting 2: two versions, one link."""
    return [make(uid="M1", status="revised", evidence=Q1),
            make(uid="M2", version=2, status="completed", evidence=Q2, revision_of="C001-v1")]


@pytest.mark.parametrize("name", MATCHERS)
def test_perfect_prediction(name):
    d = score_doc(DOC, series(), series(), TNORM, CFG)
    assert len(d[name]["pairs"]) == 2
    links = d[name]["links"]
    assert links["correct"] == links["gold_links"] == 1 and links["correct_cross_meeting"] == 1
    assert all(f["status"] and f["commitment_force"] for f in d[name]["fields"])
    assert d["n_ungrounded"] == 0


def test_invented_record_is_unsupported_and_unmatched():
    extra = make(cid="C009", action="approve", obj="parks budget", evidence="the council approved the parks budget")
    d = score_doc(DOC, series() + [extra], series(), TNORM, CFG)
    assert d["n_ungrounded"] == 1
    assert len(d["match"]["pairs"]) == 2


def test_records_are_matched_within_their_meeting_only():
    pred = make(uid="M2", status="revised", evidence=Q1)      # right record, wrong meeting
    d = score_doc(DOC, [pred], series()[:1], TNORM, CFG)
    assert d["match"]["pairs"] == []


def test_missing_link_is_counted():
    preds = series()
    preds[1].revision_of = None                                # both versions found, no link
    d = score_doc(DOC, preds, series(), TNORM, CFG)
    assert len(d["match"]["pairs"]) == 2 and d["match"]["links"]["correct"] == 0
