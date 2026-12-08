"""Field-level and aggregate metrics, plus owner helpers and Cohen's kappa shared with
src.agreement (human vs human) and src.score (system vs gold)."""
import re
from collections import Counter

from rapidfuzz import fuzz

from .match import norm

EXACT_FIELDS = ["commitment_force", "status", "uncertainty"]
TEXT_FIELDS = ["action", "object", "condition", "deadline"]
AMI_ROLES = {"project manager", "marketing", "user interface", "industrial designer"}
# Dropped before the relaxed owner comparison ("Councilmember Clark" == "Clark").
TITLES = {"councilmember", "councilman", "councilwoman", "council", "member", "president",
          "mr", "mrs", "ms", "dr", "chair", "chairman", "chairwoman", "vice", "mayor",
          "commissioner", "madam", "the"}


def owner_core(s):
    toks = norm(s).split()
    core = [t for t in toks if t not in TITLES]
    return core or toks


def owner_relaxed(a, b):
    """Same owner, ignoring case, punctuation and titles; one name contained in the other
    ("Clark" vs "Councilman Kevin Clark") or nearly identical spelling also counts."""
    ca, cb = owner_core(a), owner_core(b)
    if ca == cb:
        return True
    sa, sb = set(ca), set(cb)
    if sa and sb and (sa <= sb or sb <= sa):
        return True
    return fuzz.ratio(" ".join(ca), " ".join(cb)) >= 90


def owner_cat(s):
    n = norm(s)
    if n in ("", "unknown", "none", "null", "unclear"):
        return "unknown"
    if n in ("team", "we", "everyone", "all", "the team"):
        return "team"
    if n in AMI_ROLES:
        return "ami_role"
    return "person_or_role"


def kappa(pairs):
    """Cohen's kappa for two raters. None if undefined (no pairs, or one label everywhere)."""
    n = len(pairs)
    if not n:
        return None
    a = Counter(x for x, _ in pairs)
    b = Counter(y for _, y in pairs)
    po = sum(x == y for x, y in pairs) / n
    # Sorted so the floating-point sum, and so the output, is identical on every run.
    pe = sum(a[l] / n * b[l] / n for l in sorted(set(a) | set(b), key=str))
    return None if pe >= 1 else (po - pe) / (1 - pe)


def split_owners(s):
    parts = re.split(r",|;|&|/|\band\b", (s or "").lower())
    return {norm(p) for p in parts if norm(p)}


def owner_f1(pred, gold):
    p, g = split_owners(pred), split_owners(gold)
    if not p and not g:
        return 1.0
    if not p or not g:
        return 0.0
    tp = len(p & g)
    if tp == 0:
        return 0.0
    prec, rec = tp / len(p), tp / len(g)
    return 2 * prec * rec / (prec + rec)


def text_match(pred, gold, threshold=80):
    p, g = norm(pred), norm(gold)
    if not p and not g:
        return True
    if not p or not g:
        return False
    return fuzz.token_set_ratio(p, g) >= threshold


def score_pair(pred, gold, text_threshold=80):
    out = {"owner_f1": owner_f1(pred.owner, gold.owner)}
    for f in EXACT_FIELDS:
        out[f] = getattr(pred, f) == getattr(gold, f)
    for f in TEXT_FIELDS:
        out[f] = text_match(getattr(pred, f), getattr(gold, f), text_threshold)
    return out


def prf(tp, n_pred, n_gold):
    p = tp / n_pred if n_pred else 0.0
    r = tp / n_gold if n_gold else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def aggregate(per_uid):
    """Micro-average over all meetings."""
    n_pred = sum(u["n_pred"] for u in per_uid)
    n_gold = sum(u["n_gold"] for u in per_uid)
    tp = sum(u["n_matched"] for u in per_uid)
    ungrounded = sum(u["n_ungrounded"] for u in per_uid)
    pairs = [s for u in per_uid for s in u["pair_scores"]]

    p, r, f = prf(tp, n_pred, n_gold)
    out = {
        "meetings": len(per_uid),
        "n_pred": n_pred,
        "n_gold": n_gold,
        "n_matched": tp,
        "commitment_precision": p,
        "commitment_recall": r,
        "commitment_f1": f,
        "unsupported_rate": ungrounded / n_pred if n_pred else 0.0,
        "parse_failures": sum(u["parse_failed"] for u in per_uid),
        "invalid_records": sum(u["n_invalid"] for u in per_uid),
    }
    if pairs:
        for k in pairs[0]:
            out[f"{k}_acc" if k != "owner_f1" else k] = sum(float(s[k]) for s in pairs) / len(pairs)
    return out
