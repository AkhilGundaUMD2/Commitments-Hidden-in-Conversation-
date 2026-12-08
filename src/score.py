"""Score a run folder against the gold. No API calls, so any run can be re-scored later.

    python -m src.score runs/<run>               # (re)writes metrics.json, per_doc.json, ...
    python -m src.score runs/<run> --config config.yaml   # current thresholds instead of the run's

Inputs (written by src.run): config.json, predictions.json, usage.json.
Outputs in the run folder:
    metrics.json            all metrics below, for both matchers, overall and per corpus
    per_doc.json            counts per document (MeetingBank meeting / AMI series) and meeting
    details.json            every prediction with its grounding score, pairs and field results
    borderline_match2.csv   match2 pairs near the threshold, for the human check (H5)

Unit: a document is one MeetingBank meeting or one AMI series. Records are paired within the
same meeting, with each matcher:
    match   evidence + action/object (src.match), the main matcher
    match2  owner + action + object, no evidence (src.match2), for paraphrasing systems
Metrics per matcher:
    record precision / recall / F1, micro over meetings, 95% bootstrap CI over meetings
    field results on matched pairs: force, status, uncertainty (exact; also Cohen's kappa
        against gold); action, object, deadline, condition (fuzzy); owner token F1; owner
        (relaxed: case, punctuation, titles ignored); named-owner accuracy (only pairs whose gold
        owner is a named person, role or body, not "unknown" or "Team")
    status: F1 of the "completed" and "revised" classes on matched pairs; uncertainty-true F1
    revisions: a predicted link (record -> revision_of target) is correct if both ends are paired
        with the two ends of a gold link; precision, recall, F1, and recall on cross-meeting links
Also: unsupported rate (predictions with an evidence span not found anywhere in the document's
transcript; for an AMI series, any of its meetings, since one record may quote both the meeting
where a task was set and the one where it was done), parse
failures, invalid records, and cost, tokens and time from usage.json.
"""
import argparse
import csv
import json
import logging
import re
from pathlib import Path

import numpy as np
import yaml

from .load import load_gold, load_transcripts
from .match import grounding_score, match, norm
from .match2 import match2
from .metrics import kappa, owner_cat, owner_relaxed, prf, score_pair
from .schema import Commitment
from .validate_gold import revision_key

log = logging.getLogger(__name__)

MATCHERS = ("match", "match2")
STATUS_CLASSES = ("completed", "revised")
TEXT = ["action", "object", "deadline", "condition"]


def run_matcher(name, preds, golds, cfg):
    if name == "match":
        return match(preds, golds, cfg.get("match_threshold", 0.6), cfg.get("evidence_weight", 0.6))
    return match2(preds, golds, cfg.get("match2_threshold", 0.6), cfg.get("match2_owner_weight", 0.2))


def pair_fields(p, g, text_thr):
    f = score_pair(p, g, text_thr)
    f["owner_relaxed"] = owner_relaxed(p.owner, g.owner)
    f["gold_owner_named"] = owner_cat(g.owner) in ("person_or_role", "ami_role")
    f["force_pair"] = [p.commitment_force, g.commitment_force]       # [pred, gold]
    f["status_pair"] = [p.status, g.status]
    f["uncertainty_pair"] = [bool(p.uncertainty), bool(g.uncertainty)]
    return f


def links_of(recs):
    """[(i, target_index)] for records whose revision_of resolves; plus the unresolved count."""
    key = {(r.commitment_id, r.version): i for i, r in enumerate(recs)}
    out, broken = [], 0
    for i, r in enumerate(recs):
        if r.revision_of:
            t = key.get(revision_key(r.revision_of))
            if t is None or t == i:
                broken += 1
            else:
                out.append((i, t))
    return out, broken


def link_eval(preds, golds, pairs):
    pl, broken = links_of(preds)
    gl, _ = links_of(golds)
    m = {pi: gi for pi, gi, _ in pairs}
    gold_set = set(gl)
    hits = {(m.get(i), m.get(t)) for i, t in pl} & gold_set
    cross = [(j, s) for j, s in gl if golds[j].uid != golds[s].uid]
    return {"pred_links": len(pl), "gold_links": len(gl), "correct": len(hits),
            "gold_cross_meeting": len(cross), "correct_cross_meeting": sum(c in hits for c in cross),
            "broken_pred_links": broken}


def span_grounding(text, doc, tnorm):
    """Best grounding score of one evidence span over the document's meetings: in an AMI series a
    record may quote the meeting where a task was set and the later one where it was done."""
    return max(grounding_score(text, tnorm.get(u, "")) for u in doc["uids"])


def score_doc(doc, preds, golds, tnorm, cfg):
    g_thr = cfg.get("grounding_threshold", 90)
    # A prediction is supported if every evidence span is found in the document's transcript.
    grounding = [min((span_grounding(e.text, doc, tnorm) for e in p.evidence), default=0.0) for p in preds]
    out = {"name": doc["name"], "corpus": doc["corpus"], "uids": doc["uids"],
           "n_pred": len(preds), "n_gold": len(golds),
           "n_ungrounded": sum(s < g_thr for s in grounding), "grounding": grounding}
    for name in MATCHERS:
        pairs, per_meeting = [], {}
        for u in doc["uids"]:
            pi = [i for i, p in enumerate(preds) if p.uid == u]
            gi = [j for j, g in enumerate(golds) if g.uid == u]
            mp = run_matcher(name, [preds[i] for i in pi], [golds[j] for j in gi], cfg)
            pairs += [(pi[a], gi[b], s) for a, b, s in mp]
            per_meeting[u] = {"n_pred": len(pi), "n_gold": len(gi), "n_matched": len(mp)}
        out[name] = {
            "pairs": [[i, j, round(s, 4)] for i, j, s in pairs],
            "fields": [pair_fields(preds[i], golds[j], cfg.get("text_threshold", 80)) for i, j, _ in pairs],
            "per_meeting": per_meeting,
            "links": link_eval(preds, golds, pairs),
        }
    return out


# ---------------------------------------------------------------- aggregation

def mean(xs):
    xs = [float(x) for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def class_f1(pairs, label):
    tp = sum(p == label and g == label for p, g in pairs)
    fp = sum(p == label and g != label for p, g in pairs)
    fn = sum(p != label and g == label for p, g in pairs)
    return {"f1": prf(tp, tp + fp, tp + fn)[2] if tp + fn else None, "gold": tp + fn, "pred": tp + fp}


def bootstrap_f1(rows, n=1000, seed=0):
    """95% CI of record F1, resampling meetings. rows: [(n_pred, n_gold, n_matched)]."""
    if not rows or n <= 0:
        return None
    a = np.array(rows, dtype=float)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        s = a[rng.integers(0, len(a), len(a))].sum(axis=0)
        vals.append(2 * s[2] / (s[0] + s[1]) if s[0] + s[1] else 0.0)
    return [round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)]


def aggregate_matcher(docs, name, boot, seed):
    tp = sum(len(d[name]["pairs"]) for d in docs)
    n_pred = sum(d["n_pred"] for d in docs)
    n_gold = sum(d["n_gold"] for d in docs)
    p, r, f = prf(tp, n_pred, n_gold)
    rows = [(v["n_pred"], v["n_gold"], v["n_matched"]) for d in docs for v in d[name]["per_meeting"].values()]
    fields = [x for d in docs for x in d[name]["fields"]]
    L = {k: sum(d[name]["links"][k] for d in docs) for k in docs[0][name]["links"]} if docs else {}
    lp, lr, lf = prf(L.get("correct", 0), L.get("pred_links", 0), L.get("gold_links", 0))
    named = [x["owner_relaxed"] for x in fields if x["gold_owner_named"]]
    out = {
        "n_matched": tp, "precision": p, "recall": r, "f1": f,
        "f1_ci95": bootstrap_f1(rows, boot, seed),
        "fields": {
            "force_acc": mean(x["commitment_force"] for x in fields),
            "status_acc": mean(x["status"] for x in fields),
            "uncertainty_acc": mean(x["uncertainty"] for x in fields),
            **{f"{k}_acc": mean(x[k] for x in fields) for k in TEXT},
            "owner_f1": mean(x["owner_f1"] for x in fields),
            "owner_relaxed_acc": mean(x["owner_relaxed"] for x in fields),
            "named_owner_acc": mean(named), "named_owner_pairs": len(named),
            "force_kappa": kappa([tuple(x["force_pair"]) for x in fields]),
            "status_kappa": kappa([tuple(x["status_pair"]) for x in fields]),
            **{f"status_{c}": class_f1([tuple(x["status_pair"]) for x in fields], c) for c in STATUS_CLASSES},
            "uncertainty_true": class_f1([tuple(x["uncertainty_pair"]) for x in fields], True),
        },
        "revisions": {**L, "precision": lp, "recall": lr, "f1": lf,
                      "cross_meeting_recall": (L["correct_cross_meeting"] / L["gold_cross_meeting"]
                                               if L.get("gold_cross_meeting") else None)},
    }
    return out


def cost_summary(usage):
    calls = usage.get("calls", [])
    s = lambda k: sum(c.get(k) or 0 for c in calls)
    return {"calls": len(calls), "cost_usd": round(s("cost"), 6), "prompt_tokens": s("prompt_tokens"),
            "completion_tokens": s("completion_tokens"), "reasoning_tokens": s("reasoning_tokens"),
            "seconds": round(s("seconds"), 1),
            "truncated_outputs": sum(c.get("finish_reason") == "length" for c in calls),
            "credit_before": usage.get("credit_before"), "credit_after": usage.get("credit_after")}


def aggregate(docs, usage, boot=1000, seed=0):
    n_pred = sum(d["n_pred"] for d in docs)
    res = {"documents": len(docs), "meetings": sum(len(d["uids"]) for d in docs),
           "n_pred": n_pred, "n_gold": sum(d["n_gold"] for d in docs),
           "unsupported_rate": sum(d["n_ungrounded"] for d in docs) / n_pred if n_pred else 0.0,
           "parse_failures": sum(d.get("parse_failures", 0) for d in docs),
           "invalid_records": sum(d.get("n_invalid", 0) for d in docs),
           "uid_reassigned": sum(d.get("uid_reassigned", 0) for d in docs)}
    for name in MATCHERS:
        res[name] = aggregate_matcher(docs, name, boot, seed)
        res[name]["by_corpus"] = {}
        for c in ("meetingbank", "ami"):
            ds = [d for d in docs if d["corpus"] == c]
            if ds:
                a = aggregate_matcher(ds, name, boot, seed)
                res[name]["by_corpus"][c] = {"n_pred": sum(d["n_pred"] for d in ds),
                                             "n_gold": sum(d["n_gold"] for d in ds),
                                             **{k: a[k] for k in ("n_matched", "precision", "recall", "f1", "f1_ci95")},
                                             "fields": a["fields"], "revisions": a["revisions"]}
    res["cost"] = cost_summary(usage)
    return res


# ---------------------------------------------------------------- run folder

def borderline_rows(doc, preds, golds, d, cfg, band=0.1):
    thr = cfg.get("match2_threshold", 0.6)
    ev_pairs = {(i, j) for i, j, _ in d["match"]["pairs"]}
    rows = []
    for u in doc["uids"]:
        pi = [i for i, p in enumerate(preds) if p.uid == u]
        gi = [j for j, g in enumerate(golds) if g.uid == u]
        for a, b, s in match2([preds[i] for i in pi], [golds[j] for j in gi], thr - band,
                              cfg.get("match2_owner_weight", 0.2)):
            if s > thr + band:
                continue
            p, g = preds[pi[a]], golds[gi[b]]
            rows.append({"document": doc["name"], "meeting": u, "match2_score": round(s, 3),
                         "match2_pairs_it": s >= thr, "evidence_matcher_pairs_it": (pi[a], gi[b]) in ev_pairs,
                         "pred_id": f"{p.commitment_id} v{p.version}", "gold_id": f"{g.commitment_id} v{g.version}",
                         "pred_owner": p.owner, "pred_action_object": f"{p.action} / {p.object or ''}",
                         "gold_owner": g.owner, "gold_action_object": f"{g.action} / {g.object or ''}",
                         "pred_evidence": p.evidence_text[:300], "gold_evidence": g.evidence_text[:300],
                         "same_commitment": ""})
    return rows


def score_run(run_dir, cfg=None, boot=1000, seed=0):
    run_dir = Path(run_dir)
    run_cfg = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
    cfg = {**run_cfg, **(cfg or {})}
    pred_doc = json.loads((run_dir / "predictions.json").read_text(encoding="utf-8"))
    usage = json.loads((run_dir / "usage.json").read_text(encoding="utf-8")) if (run_dir / "usage.json").exists() else {}
    gold = load_gold(cfg["gold_path"])
    uids = [u for d in pred_doc["documents"] for u in d["uids"]]
    tnorm = {u: norm(t) for u, t in load_transcripts(uids, cfg).items()}

    docs, details, border = [], [], []
    for doc in pred_doc["documents"]:
        preds = [Commitment.model_validate(r) for r in doc["records"]]
        golds = [g for u in doc["uids"] for g in gold.get(u, [])]
        d = score_doc(doc, preds, golds, tnorm, cfg)
        d["parse_failures"] = sum(int(x.get("parse_failed", False)) + x.get("parse_failed_windows", 0)
                                  for x in doc.get("units", []))
        d["n_invalid"] = sum(len(x.get("invalid", [])) for x in doc.get("units", []))
        d["uid_reassigned"] = doc.get("uid_reassigned", 0)
        # Call ids: "<doc>", "<meeting>", "<doc>#w12" (tracker window), "<meeting>.summary", "... .retry".
        d["cost_usd"] = round(sum(c.get("cost") or 0 for c in usage.get("calls", [])
                                  if re.split(r"#|\.retry|\.summary", str(c.get("uid")))[0]
                                  in [doc["name"], *doc["uids"]]), 6)
        docs.append(d)
        border += borderline_rows(doc, preds, golds, d, cfg)
        details.append({
            "document": doc["name"], "corpus": doc["corpus"],
            "predictions": [{**p.model_dump(), "grounding_score": s} for p, s in zip(preds, d["grounding"])],
            "gold": [g.model_dump() for g in golds],
            **{name: {"pairs": [{"pred": f"{preds[i].commitment_id} v{preds[i].version}",
                                 "gold": f"{golds[j].commitment_id} v{golds[j].version}",
                                 "score": s, "fields": f}
                                for (i, j, s), f in zip(d[name]["pairs"], d[name]["fields"])],
                      "unmatched_pred": [f"{p.commitment_id} v{p.version}" for i, p in enumerate(preds)
                                         if i not in {x[0] for x in d[name]["pairs"]}],
                      "unmatched_gold": [f"{g.commitment_id} v{g.version}" for j, g in enumerate(golds)
                                         if j not in {x[1] for x in d[name]["pairs"]}],
                      "links": d[name]["links"]} for name in MATCHERS},
        })

    metrics = {"run": {k: run_cfg.get(k, "direct" if k == "system" else None)
                       for k in ("system", "model", "reasoning_effort", "prompt", "summary_prompt", "split",
                                 "name", "temperature", "seed", "max_tokens")},
               "thresholds": {k: cfg.get(k) for k in ("grounding_threshold", "match_threshold", "evidence_weight",
                                                      "text_threshold", "match2_threshold", "match2_owner_weight")},
               "bootstrap": {"resamples": boot, "seed": seed, "unit": "meeting"},
               **aggregate(docs, usage, boot, seed)}
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    (run_dir / "per_doc.json").write_text(json.dumps(
        [{k: v for k, v in d.items() if k not in ("grounding", *MATCHERS)} |
         {name: {"n_matched": len(d[name]["pairs"]), "per_meeting": d[name]["per_meeting"],
                 "links": d[name]["links"]} for name in MATCHERS} for d in docs], indent=2) + "\n", encoding="utf-8")
    (run_dir / "details.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    if border:
        with open(run_dir / "borderline_match2.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(border[0]))
            w.writeheader()
            w.writerows(border)
    return metrics


def summary_lines(m):
    out = []
    for name in MATCHERS:
        x = m[name]
        out.append(f"  {name:7s} P {x['precision']:.3f}  R {x['recall']:.3f}  F1 {x['f1']:.3f} {x['f1_ci95']}  "
                   f"force {x['fields']['force_acc'] or 0:.2f}  status {x['fields']['status_acc'] or 0:.2f}  "
                   f"links F1 {x['revisions']['f1']:.2f}")
    c = m["cost"]
    out.append(f"  pred {m['n_pred']} / gold {m['n_gold']}  unsupported {m['unsupported_rate']:.2f}  "
               f"cost ${c['cost_usd']:.4f}  tokens {c['prompt_tokens']} in / {c['completion_tokens']} out "
               f"({c['reasoning_tokens']} reasoning)  {c['seconds']}s")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--config", help="take thresholds and gold_path from this config instead of the run's")
    ap.add_argument("--boot", type=int, default=1000)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    override = None
    if args.config:
        c = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
        override = {k: c[k] for k in ("gold_path", "grounding_threshold", "match_threshold", "evidence_weight",
                                      "text_threshold", "match2_threshold", "match2_owner_weight") if k in c}
    for r in args.run_dirs:
        m = score_run(r, override, args.boot)
        print(r)
        print("\n".join(summary_lines(m)))


if __name__ == "__main__":
    main()
