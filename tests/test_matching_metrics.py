"""Record matchers (`match`, `match2`), grounding, and the metric helpers."""
import pytest

from src.match import grounding_score, match, norm, pair_score
from src.match2 import match2, pair_score2
from src.metrics import kappa, owner_cat, owner_relaxed, prf


# ---------------------------------------------------------------- grounding

def test_grounding_exact_quote_scores_100():
    t = norm("Project Manager: Um I'll send the minutes after the meeting. Okay.")   # as the pipeline passes it
    assert grounding_score("I'll send the minutes after the meeting", t) == 100.0


def test_grounding_invented_quote_scores_low():
    t = norm("Project Manager: Um I'll send the minutes after the meeting. Okay.")
    assert grounding_score("the board approved a new budget for parks", t) < 90


def test_grounding_empty_quote_scores_0():
    assert grounding_score("", "anything") == 0.0


# ---------------------------------------------------------------- matchers

def test_identical_records_score_1(rec):
    assert pair_score(rec(), rec()) == pytest.approx(1.0)
    assert pair_score2(rec(), rec()) == pytest.approx(1.0)


def test_matching_is_one_to_one(rec):
    pairs = match([rec(cid="P1"), rec(cid="P2")], [rec()])
    assert len(pairs) == 1


def test_below_threshold_is_not_a_match(rec):
    pred = rec(action="approve", obj="parks budget", evidence="xyzxyz")
    assert match([pred], [rec(evidence="qwqwqw")]) == []


def test_match2_is_fair_to_paraphrased_evidence(rec):
    """The midterm feedback: a system that quotes a summary, not the transcript, fails the
    evidence-weighted matcher even when the commitment is the same. match2 ignores evidence."""
    gold = rec(evidence="qwqwqw")                 # no character in common with the prediction's quote
    pred = rec(evidence="xyzxyz")
    assert pair_score(pred, gold) == pytest.approx(0.4)    # 0.6 * evidence (0) + 0.4 * action/object (1)
    assert match([pred], [gold]) == []
    assert len(match2([pred], [gold])) == 1


def test_match2_owner_weight(rec):
    """Owner weight 0.2: an unknown owner against a named one costs 0.2."""
    assert pair_score2(rec(owner="unknown"), rec()) == pytest.approx(0.8)
    assert pair_score2(rec(owner="unknown"), rec(owner="unknown")) == pytest.approx(0.9)


# ---------------------------------------------------------------- metric helpers

def test_prf():
    assert prf(3, 4, 6) == pytest.approx((0.75, 0.5, 0.6))
    assert prf(0, 0, 5) == (0.0, 0.0, 0.0)


def test_kappa():
    assert kappa([("a", "a"), ("b", "b"), ("a", "a")]) == pytest.approx(1.0)
    assert kappa([("a", "a"), ("a", "b"), ("b", "b"), ("b", "a")]) == pytest.approx(0.0)
    assert kappa([("a", "a"), ("a", "a")]) is None        # one label everywhere: undefined
    assert kappa([]) is None


@pytest.mark.parametrize("a,b,same", [
    ("Clark", "Councilman Kevin Clark", True),            # name inside a longer name with a title
    ("Project Manager", "project manager.", True),        # case and punctuation
    ("Desair", "Desai", True),                            # near-identical spelling
    ("Marketing", "User Interface", False),
    ("Industrial Designer, Marketing", "Marketing", True),  # one owner inside the other
])
def test_owner_relaxed(a, b, same):
    assert owner_relaxed(a, b) is same


@pytest.mark.parametrize("owner,cat", [
    ("we", "team"), ("Team", "team"), ("", "unknown"), (None, "unknown"), ("unknown", "unknown"),
    ("Project Manager", "ami_role"), ("Councilman Clark", "person_or_role"), ("city staff", "person_or_role"),
])
def test_owner_category(owner, cat):
    assert owner_cat(owner) == cat
