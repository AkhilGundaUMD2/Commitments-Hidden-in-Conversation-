"""match2: pair records by what the commitment is (owner + action + object), ignoring evidence.

The main matcher (src.match) leans on evidence quotes (60% of the pair score). That is fair to
systems that quote the transcript, but it penalizes systems that paraphrase, such as
summarize-then-extract. match2 is the second matcher we report next to it: the same one-to-one
assignment, but the pair score uses only the content of the commitment:

    score = (1 - owner_weight) * action_object + owner_weight * owner

    action_object  rapidfuzz token_set_ratio of "action object" (0-1), as in src.match
    owner          1.0 if the owners are the same (src.metrics.owner_relaxed: case, punctuation
                   and titles ignored, one name inside the other counts); 0.5 if both are
                   "unknown" (agreeing that nobody is named says little about which commitment
                   it is); otherwise the owner token F1 (src.metrics.owner_f1), so
                   "Marketing, User Interface" vs "Marketing" gets partial credit

Records are only paired within the same meeting (run code calls this per meeting), so the
same task said in two meetings of a series cannot be swapped.

Defaults (config `match2_threshold`, `match2_owner_weight`) were calibrated on human data, not
on system output: `python -m src.calibrate_match2` picks the setting under which match2 best
reproduces the evidence-based pairing of the two annotators' first passes, where the evidence
matcher is reliable because both annotators quote the transcript verbatim.
"""
import numpy as np
from rapidfuzz import fuzz
from scipy.optimize import linear_sum_assignment

from .match import norm
from .metrics import owner_cat, owner_f1, owner_relaxed

# Chosen by src.calibrate_match2 (results/match2_calibration/): pair F1 0.870 against the
# evidence-based pairing of the two first passes.
DEFAULT_THRESHOLD = 0.6
DEFAULT_OWNER_WEIGHT = 0.2


def owner_similarity(a, b):
    ua, ub = owner_cat(a) == "unknown", owner_cat(b) == "unknown"
    if ua and ub:
        return 0.5
    if ua or ub:
        return 0.0
    if owner_relaxed(a, b):
        return 1.0
    return owner_f1(a, b)


def pair_score2(pred, gold, owner_weight=DEFAULT_OWNER_WEIGHT):
    ao = fuzz.token_set_ratio(
        norm(f"{pred.action} {pred.object or ''}"),
        norm(f"{gold.action} {gold.object or ''}"),
    ) / 100
    return (1 - owner_weight) * ao + owner_weight * owner_similarity(pred.owner, gold.owner)


def score_matrix2(preds, golds, owner_weight=DEFAULT_OWNER_WEIGHT):
    return np.array([[pair_score2(p, g, owner_weight) for g in golds] for p in preds])


def match2(preds, golds, threshold=DEFAULT_THRESHOLD, owner_weight=DEFAULT_OWNER_WEIGHT):
    """One-to-one matching on content. Returns [(pred_idx, gold_idx, score), ...]."""
    if not preds or not golds:
        return []
    m = score_matrix2(preds, golds, owner_weight)
    rows, cols = linear_sum_assignment(-m)
    return [(int(r), int(c), float(m[r, c])) for r, c in zip(rows, cols) if m[r, c] >= threshold]
