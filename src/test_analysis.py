"""Secondary analyses of the TEST runs (offline, no API calls, run folders unchanged).

    python -m src.test_analysis        # results/test/analysis.md + analysis.json

The primary result is results/test/systems.md (record F1, paired bootstrap, decision rule in
results/paper_notes.md, decision log #19). This script adds what the midterm report promised
beyond it, plus robustness checks (decision log #20-#23):
  1. each system's F1 with a 95% CI (its 3 runs pooled, bootstrap over meetings)
  2. field accuracy on matched pairs, every field, both matchers
  3. force confusion matrix (RQ1)
  4. completion and cancellation (RQ3)
  5. revision links by kind of change, and whether the changed field is right (RQ3)
  6. evidence P/R/F1 on match2 pairs (RQ2)
  7. midterm hypothesis (i): paired tests on owner, condition, deadline, completion and links
  8. threshold sensitivity of the primary comparisons
  9. DEV vs TEST, every metric of the main tables (RQ4)
Every run is re-scored in memory with src.score's own functions; at the frozen thresholds this
reproduces each run's metrics.json (checked). Deterministic (seed 0).
"""
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import yaml
from rapidfuzz import fuzz

from .compare_runs import COLS, f1_from
from .load import load_gold, load_transcripts
from .match import norm
from .schema import Commitment
from .score import MATCHERS, aggregate_matcher, links_of, score_doc
from .tracker import SENT

OUT = Path("results/test")
TEST_SPEC = OUT / "systems.json"
DEV_CSV, TEST_CSV = Path("results/dev_final/systems.csv"), OUT / "systems.csv"
N_BOOT, SEED = 10000, 0
SYSTEMS = ["direct", "tracker", "summarize-then-extract"]
PRIMARY = [["direct", "summarize-then-extract"], ["direct", "tracker"], ["tracker", "summarize-then-extract"]]
H1 = [["tracker", "direct"], ["tracker", "summarize-then-extract"]]   # midterm hypothesis (i)
FORCES = ["suggestion", "intention", "conditional_promise", "firm_commitment"]
END = ("completed", "cancelled")
THRESHOLDS = (0.5, 0.6, 0.7)
KINDS = {  # kind of change in a gold revision -> pair field that must be right in the new version
    "completion": "status", "cancellation": "status", "reassignment": "owner_relaxed",
    "deadline change": "deadline", "force change": "commitment_force", "action/object change": "action_object",
}

CFG = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
GOLD = load_gold(CFG["gold_path"])


# ---------------------------------------------------------------- loading and re-scoring

def load_texts(spec):
    first = Path(next(iter(spec["groups"].values()))[0])
    docs = json.loads((first / "predictions.json").read_text(encoding="utf-8"))["documents"]
    uids = [u for d in docs for u in d["uids"]]
    return uids, load_transcripts(uids, CFG)


def rescore(run, tnorm, overrides=None):
    """[{doc, preds, golds, d}] for one run; d = src.score.score_doc output."""
    run = Path(run)
    cfg = {**json.loads((run / "config.json").read_text(encoding="utf-8")), **(overrides or {})}
    out = []
    for doc in json.loads((run / "predictions.json").read_text(encoding="utf-8"))["documents"]:
        preds = [Commitment.model_validate(r) for r in doc["records"]]
        golds = [g for u in doc["uids"] for g in GOLD.get(u, [])]
        out.append({"doc": doc, "preds": preds, "golds": golds, "d": score_doc(doc, preds, golds, tnorm, cfg)})
    return out


def check_reproduces(run, rs):
    m = json.loads((Path(run) / "metrics.json").read_text(encoding="utf-8"))
    for name in MATCHERS:
        got = sum(len(x["d"][name]["pairs"]) for x in rs)
        assert got == m[name]["n_matched"], (run, name, got, m[name]["n_matched"])


# ---------------------------------------------------------------- statistics

def meeting_counts(runs_rs, matcher, meetings):
    """array [meeting, (n_pred, n_gold, n_matched)] summed over runs."""
    acc = {u: [0, 0, 0] for u in meetings}
    for rs in runs_rs:
        for x in rs:
            for u, c in x["d"][matcher]["per_meeting"].items():
                acc[u][0] += c["n_pred"]; acc[u][1] += c["n_gold"]; acc[u][2] += c["n_matched"]
    return np.array([acc[u] for u in meetings], dtype=float)


def boot_idx(n_units):
    return np.random.default_rng(SEED).integers(0, n_units, size=(N_BOOT, n_units))


def ci_p(d):
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(lo), float(hi), float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean())))


def f1_ci(A):
    lo, hi = np.percentile(f1_from(A[boot_idx(len(A))].sum(1)), [2.5, 97.5])
    return float(f1_from(A.sum(0))), float(lo), float(hi)


def paired_f1(A, B):
    """Same procedure as src.compare_runs.paired_bootstrap (counts per meeting, pooled runs)."""
    idx = boot_idx(len(A))
    d = f1_from(A[idx].sum(1)) - f1_from(B[idx].sum(1))
    fa, fb = float(f1_from(A.sum(0))), float(f1_from(B.sum(0)))
    return (fa, fb, fa - fb, *ci_p(d))


def paired_records(a, b):
    """a, b: {(meeting, gold key): mean correctness over the runs that matched it}. Compares on
    the gold records both systems matched; bootstrap over meetings of the mean difference."""
    keys = sorted(set(a) & set(b))
    if not keys:
        return None
    ms = sorted({k[0] for k in keys})
    s = np.array([[sum(a[k] - b[k] for k in keys if k[0] == m), sum(1 for k in keys if k[0] == m)] for m in ms])
    sa = sum(a[k] for k in keys) / len(keys)
    sb = sum(b[k] for k in keys) / len(keys)
    tot = s[boot_idx(len(ms))].sum(1)
    d = tot[:, 0] / np.maximum(tot[:, 1], 1)
    return {"n": len(keys), "a": sa, "b": sb, "diff": sa - sb, **dict(zip(("lo", "hi", "p"), ci_p(d)))}


def mean_range(xs):
    xs = [x for x in xs if x is not None]
    return (statistics.mean(xs), min(xs), max(xs)) if xs else (None, None, None)


# ---------------------------------------------------------------- per-record helpers

def field_ok(f, field):
    return bool(f["action"] and f["object"]) if field == "action_object" else bool(f[field])


def per_gold(runs_rs, matcher, field, keep):
    acc = defaultdict(list)
    for rs in runs_rs:
        for x in rs:
            for (i, j, _), f in zip(x["d"][matcher]["pairs"], x["d"][matcher]["fields"]):
                g = x["golds"][j]
                if keep(g, f):
                    acc[(g.uid, g.commitment_id, g.version)].append(float(field_ok(f, field)))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def kinds_of(new, old):
    from .metrics import owner_relaxed
    k = []
    if new.status == "completed":
        k.append("completion")
    if new.status == "cancelled":
        k.append("cancellation")
    if not owner_relaxed(new.owner, old.owner):
        k.append("reassignment")
    if norm(new.deadline or "") != norm(old.deadline or ""):
        k.append("deadline change")
    if new.commitment_force != old.commitment_force:
        k.append("force change")
    if norm(f"{new.action} {new.object or ''}") != norm(f"{old.action} {old.object or ''}"):
        k.append("action/object change")
    return k


def link_hits(x, matcher="match"):
    pl, _ = links_of(x["preds"])
    gl, _ = links_of(x["golds"])
    m = {i: j for i, j, _ in x["d"][matcher]["pairs"]}
    return pl, gl, {(m.get(i), m.get(t)) for i, t in pl} & set(gl), m


def link_counts(runs_rs, meetings, matcher="match"):
    """[meeting, (pred links, gold links, correct)] summed over runs; a link belongs to the
    meeting of its newer version."""
    acc = {u: [0, 0, 0] for u in meetings}
    for rs in runs_rs:
        for x in rs:
            pl, gl, hits, _ = link_hits(x, matcher)
            for i, _ in pl:
                acc[x["preds"][i].uid][0] += 1
            for j, _ in gl:
                acc[x["golds"][j].uid][1] += 1
            for j, _ in hits:
                acc[x["golds"][j].uid][2] += 1
    return np.array([acc[u] for u in meetings], dtype=float)


# ---------------------------------------------------------------- evidence (RQ2)

class Evidence:
    """Maps a quote to the transcript sentences it covers. A sentence counts as cited if the
    aligned quote covers at least a third of the shorter of the two (sentence or quote)."""

    def __init__(self, texts):
        self.units = {}
        for u, t in texts.items():
            parts = [n for line in t.splitlines() for s in SENT.split(line) if (n := norm(s))]
            spans, pos = [], 0
            for n in parts:
                spans.append((pos, pos + len(n)))
                pos += len(n) + 1
            self.units[u] = (" ".join(parts), spans)
        self.cache = {}

    def cite(self, text, uids):
        key = (text, tuple(uids))
        if key not in self.cache:
            self.cache[key] = self._cite(norm(text), uids)
        return self.cache[key]

    def _cite(self, e, uids):
        if not e:
            return set()
        best = None
        for u in uids:
            joined, _ = self.units[u]
            p = joined.find(e)
            if p >= 0:
                best = (100.0, u, p, p + len(e))
                break
            r = fuzz.partial_ratio_alignment(e, joined, score_cutoff=90)
            if r and (best is None or r.score > best[0]):
                best = (r.score, u, r.dest_start, r.dest_end)
        if best is None:
            return set()
        _, u, a, b = best
        return {(u, k) for k, (s0, s1) in enumerate(self.units[u][1])
                if min(b, s1) - max(a, s0) >= max(1, min(s1 - s0, b - a) / 3)}

    def of(self, rec, uids):
        return set().union(*[self.cite(e.text, uids) for e in rec.evidence]) if rec.evidence else set()


def evidence_prf(rs, ev):
    tp = n_p = n_g = any_hit = n_pairs = 0
    for x in rs:
        uids = x["doc"]["uids"]
        for i, j, _ in x["d"]["match2"]["pairs"]:
            p, g = ev.of(x["preds"][i], uids), ev.of(x["golds"][j], uids)
            tp += len(p & g); n_p += len(p); n_g += len(g)
            any_hit += bool(p & g); n_pairs += 1
    P = tp / n_p if n_p else None
    R = tp / n_g if n_g else None
    F = 2 * P * R / (P + R) if P and R else (0.0 if P is not None and R is not None else None)
    return {"precision": P, "recall": R, "f1": F, "pairs": n_pairs,
            "pairs_sharing_a_sentence": any_hit / n_pairs if n_pairs else None}


# ---------------------------------------------------------------- formatting

def f3(x):
    return "–" if x is None else f"{x:.3f}"


def f2(x):
    return "–" if x is None else f"{x:.2f}"


def mr(t, f=f3):
    m, lo, hi = t
    return "–" if m is None else f"{f(m)} ({f(lo)}–{f(hi)})"


def diff_cell(r):
    return f"{r['diff']:+.3f} [{r['lo']:+.3f}, {r['hi']:+.3f}]"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]


# ---------------------------------------------------------------- main

def main():
    spec = json.loads(TEST_SPEC.read_text(encoding="utf-8"))
    uids, texts = load_texts(spec)
    uids = sorted(uids)   # same meeting order as src.compare_runs, so the bootstrap draws are identical
    tnorm = {u: norm(t) for u, t in texts.items()}
    groups = {s: spec["groups"][s] for s in SYSTEMS}
    print("re-scoring", sum(len(v) for v in groups.values()), "runs ...")
    R = {s: [rescore(r, tnorm) for r in runs] for s, runs in groups.items()}
    for s, runs in groups.items():
        for r, rs in zip(runs, R[s]):
            check_reproduces(r, rs)
    res, L = {}, ["# TEST: secondary analyses", "",
                  "Made by `python -m src.test_analysis` from the TEST runs in `results/test/systems.json` "
                  "(offline; every run re-scored in memory with `src.score`, reproducing its `metrics.json`). "
                  "The **primary** result and the decision rule are in `systems.md` and in `results/paper_notes.md` "
                  "(decision log #19). Everything here is secondary: numbers the midterm report promised (RQ1–RQ4, "
                  "hypothesis i) and robustness checks added after TEST (decision log #20–#23). "
                  "Runs: 3 per system; \"pooled\" = the 3 runs' counts summed; \"mean (min–max)\" = over the 3 runs.", ""]

    # 1. per-system CI
    L += ["## 1. Each system's F1 with a 95% CI", "",
          "Runs pooled; bootstrap over the 15 TEST meetings (10,000 resamples, seed 0).", ""]
    rows, res["f1_ci"] = [], {}
    for s in SYSTEMS:
        cells = []
        for name in MATCHERS:
            f, lo, hi = f1_ci(meeting_counts(R[s], name, uids))
            res["f1_ci"].setdefault(s, {})[name] = {"f1": f, "lo": lo, "hi": hi}
            cells.append(f"{f:.3f} [{lo:.3f}, {hi:.3f}]")
        rows.append([s, *cells])
    L += table(["System", "`match` F1 [95% CI]", "`match2` F1 [95% CI]"], rows) + [""]

    # 2. fields
    L += ["## 2. Field accuracy on matched pairs (midterm: all fields)", "",
          "Mean (min–max) over the 3 runs, each run's accuracy over its own matched pairs (as in `systems.md`). "
          "Force, status, uncertainty: exact. Action, object, deadline, condition: token-set similarity ≥ 80. "
          "Owner: relaxed (case, punctuation, titles ignored); named = gold owner is a named person, role or "
          "body. κ = Cohen's kappa of the system's label against gold on matched pairs. **Uncertainty is "
          "not a reliable target:** the annotators' own κ on it was ≈ 0 (`results/agreement/`).", ""]
    FIELDS = [("force_acc", "Force"), ("status_acc", "Status"), ("owner_relaxed_acc", "Owner"),
              ("named_owner_acc", "Named owner"), ("action_acc", "Action"), ("object_acc", "Object"),
              ("deadline_acc", "Deadline"), ("condition_acc", "Condition"), ("uncertainty_acc", "Uncertainty"),
              ("force_kappa", "κ force"), ("status_kappa", "κ status")]
    res["fields"] = {}
    for name in MATCHERS:
        rows = []
        for s in SYSTEMS:
            agg = [aggregate_matcher([x["d"] for x in rs], name, 0, 0) for rs in R[s]]
            vals = {k: mean_range([a["fields"][k] for a in agg]) for k, _ in FIELDS}
            vals["pairs"] = mean_range([a["n_matched"] for a in agg])
            res["fields"].setdefault(name, {})[s] = vals
            rows.append([s, f"{vals['pairs'][0]:.0f}"] + [mr(vals[k], f2) for k, _ in FIELDS])
        L += [f"**On `{name}` pairs**", ""] + table(["System", "Pairs"] + [h for _, h in FIELDS], rows) + [""]

    # 3. force confusion
    L += ["## 3. Force confusion matrix (RQ1)", "",
          "Matched pairs under `match`, counts summed over the 3 runs. Rows: gold force; columns: predicted.", ""]
    res["force_confusion"] = {}
    for s in SYSTEMS:
        c = Counter()
        for rs in R[s]:
            for x in rs:
                for f in x["d"]["match"]["fields"]:
                    c[(f["force_pair"][1], f["force_pair"][0])] += 1
        res["force_confusion"][s] = {f"{g}->{p}": n for (g, p), n in sorted(c.items())}
        rows = []
        for g in FORCES:
            n = sum(c[(g, p)] for p in FORCES)
            rows.append([g] + [c[(g, p)] for p in FORCES] + [n, f2(c[(g, g)] / n) if n else "–"])
        L += [f"**{s}**", ""] + table(["gold \\ pred"] + FORCES + ["total", "recall"], rows) + [""]

    # 4. completion / cancellation
    L += ["## 4. Completion and cancellation (RQ3)", "",
          "Gold records whose status is completed or cancelled. Found = matched (under `match`); right status "
          "= matched and the predicted status equals the gold status. Rates pooled over the 3 runs "
          "(denominator 3 × gold).", ""]
    rows, res["end_status"] = [], {}
    for st in END:
        n_gold = sum(1 for u in uids for g in GOLD.get(u, []) if g.status == st)
        for s in SYSTEMS:
            found = right = 0
            for rs in R[s]:
                for x in rs:
                    for (i, j, _), f in zip(x["d"]["match"]["pairs"], x["d"]["match"]["fields"]):
                        if x["golds"][j].status == st:
                            found += 1; right += bool(f["status"])
            den = 3 * n_gold
            res["end_status"].setdefault(st, {})[s] = {"gold": n_gold, "found": found / den if den else None,
                                                       "right_given_found": right / found if found else None,
                                                       "right": right / den if den else None}
            v = res["end_status"][st][s]
            rows.append([st, n_gold, s, f2(v["found"]), f2(v["right_given_found"]), f2(v["right"])])
    L += table(["Gold status", "Gold records", "System", "Found", "Right status, if found", "Found and right"], rows)
    L += ["", "TEST has a single cancelled record, so cancellation cannot be measured on this data.", ""]

    # 5. links by kind
    gl_all = []
    for x in R["direct"][0]:
        for j, t in links_of(x["golds"])[0]:
            gl_all.append(kinds_of(x["golds"][j], x["golds"][t]))
    kind_n = Counter(k for ks in gl_all for k in ks)
    L += ["## 5. Revision links by kind of change (RQ3)", "",
          f"The {len(gl_all)} gold revision links in TEST, by what changes from the old to the new version "
          "(a link can count in several rows). Found = the system links the two matched versions (`match` "
          "pairs, as in Link F1); found and right = also the changed field is right in the new version. "
          "Pooled over the 3 runs (denominator 3 × links). Small counts: describe, don't test.", ""]
    rows, res["links_by_kind"] = [], {}
    for kind, field in KINDS.items():
        n = kind_n.get(kind, 0)
        for s in SYSTEMS:
            found = right = 0
            for rs in R[s]:
                for x in rs:
                    _, _, hits, m = link_hits(x)
                    inv = defaultdict(list)
                    for i, j, _ in x["d"]["match"]["pairs"]:
                        inv[j].append(i)
                    fields = {(i, j): f for (i, j, _), f in zip(x["d"]["match"]["pairs"], x["d"]["match"]["fields"])}
                    for j, t in hits:
                        if kind not in kinds_of(x["golds"][j], x["golds"][t]):
                            continue
                        found += 1
                        right += any(field_ok(fields[(i, j)], field) for i in inv[j])
            v = {"links": n, "found": found / (3 * n) if n else None, "found_and_right": right / (3 * n) if n else None}
            res["links_by_kind"].setdefault(kind, {})[s] = v
            rows.append([kind, n, s, f2(v["found"]), f2(v["found_and_right"])])
    L += table(["Kind of change", "Gold links", "System", "Found", "Found and right"], rows) + [""]

    # 6. evidence
    ev = Evidence(texts)
    L += ["## 6. Evidence P/R/F1 on `match2` pairs (RQ2)", "",
          "Each quote is mapped to the transcript sentences it covers (a sentence counts if the aligned quote "
          "covers at least a third of the shorter of the two). Per matched pair, the system's cited sentences "
          "are compared with the gold's; micro over pairs. `match2` pairs are used because `match` pairs records "
          "partly by evidence overlap, which would inflate this. Summarize-then-extract quotes its summaries, so "
          "its evidence is mostly not in the transcript by design.", ""]
    mapped = [bool(ev.of(g, x["doc"]["uids"])) for x in R["direct"][0] for g in x["golds"]]
    res["evidence_gold_mapped"] = sum(mapped) / len(mapped)
    L += [f"Check of the mapping: {sum(mapped)} of {len(mapped)} gold records ({sum(mapped) / len(mapped):.0%}) "
          "map to at least one transcript sentence.", ""]
    rows, res["evidence"] = [], {}
    for s in SYSTEMS:
        per = [evidence_prf(rs, ev) for rs in R[s]]
        v = {k: mean_range([p[k] for p in per]) for k in ("precision", "recall", "f1", "pairs_sharing_a_sentence")}
        res["evidence"][s] = v
        rows.append([s, mr(v["precision"]), mr(v["recall"]), mr(v["f1"]), mr(v["pairs_sharing_a_sentence"], f2)])
    L += table(["System", "Evidence P", "Evidence R", "Evidence F1", "Pairs citing ≥ 1 gold sentence"], rows) + [""]

    # 7. hypothesis (i)
    L += ["## 7. Midterm hypothesis (i): paired tests on fields and links", "",
          "The midterm report hypothesized that the tracker beats both baselines on F1 and on owner, condition, "
          "timing, revision and completion accuracy, with paired-bootstrap 95% CIs excluding zero. F1 is the "
          "primary comparison (`systems.md`). Here, as secondary tests: field accuracies are compared **on the "
          "gold records both systems matched** (each record's correctness averaged over the runs that matched "
          "it), so both systems are judged on the same records; links compare link F1 with runs pooled per "
          "meeting (a link belongs to the meeting of its newer version; a link is correct if both ends are paired "
          "with the two ends of a gold link, under each matcher). Bootstrap over meetings, 10,000 resamples, seed 0. Same rule as the primary result: "
          "a difference counts only if the CI excludes 0 under both matchers.", ""]
    metrics = [
        ("Named-owner accuracy", "owner_relaxed", lambda g, f: f["gold_owner_named"]),
        ("Condition accuracy", "condition", lambda g, f: True),
        ("Deadline (timing) accuracy", "deadline", lambda g, f: True),
        ("Completion accuracy", "status", lambda g, f: g.status in END),
    ]
    rows, res["hypothesis_i"] = [], {}
    for a, b in H1:
        for label, field, keep in metrics:
            cell = {}
            for name in MATCHERS:
                cell[name] = paired_records(per_gold(R[a], name, field, keep), per_gold(R[b], name, field, keep))
            res["hypothesis_i"][f"{a} - {b}: {label}"] = cell
            ok = all(c and (c["lo"] > 0 or c["hi"] < 0) for c in cell.values())
            c1, c2 = cell["match"], cell["match2"]
            rows.append([f"{a} − {b}", label, c1["n"] if c1 else 0,
                         f"{f2(c1['a'])} vs {f2(c1['b'])}" if c1 else "–", diff_cell(c1) if c1 else "–",
                         diff_cell(c2) if c2 else "–", ("**" + (a if c1["diff"] > 0 else b) + " better**") if ok else "no difference detected"])
        lk = {n: paired_f1(link_counts(R[a], uids, n), link_counts(R[b], uids, n)) for n in MATCHERS}
        res["hypothesis_i"][f"{a} - {b}: link F1"] = {n: dict(zip(("a", "b", "diff", "lo", "hi", "p"), c)) for n, c in lk.items()}
        ok = all(c[3] > 0 or c[4] < 0 for c in lk.values())
        n_links = int(link_counts(R[b], uids)[:, 1].sum() / len(R[b]))
        rows.append([f"{a} − {b}", "Revision link F1", n_links, f"{lk['match'][0]:.2f} vs {lk['match'][1]:.2f}",
                     *[f"{c[2]:+.3f} [{c[3]:+.3f}, {c[4]:+.3f}]" for c in lk.values()],
                     ("**" + (a if lk['match'][2] > 0 else b) + " better**") if ok else "no difference detected"])
    L += table(["Comparison", "Metric", "Records (links)", "A vs B (`match`)", "A − B `match` [95% CI]",
                "A − B `match2` [95% CI]", "Verdict"], rows)
    L += ["", "Records = gold records matched by both systems under `match` (for links: gold links). Hypothesis "
          "(i) holds only if the tracker is better in every row; read the verdicts row by row.", ""]

    # 8. thresholds
    L += ["## 8. Threshold sensitivity of the primary comparisons (robustness, added after TEST)", "",
          "Both matchers' thresholds set to 0.5, 0.6 (frozen) and 0.7, runs re-scored in memory, same paired "
          "bootstrap. Verdicts use the decision rule (CI excludes 0 under both matchers).", ""]
    rows, res["thresholds"] = [], {}
    for thr in THRESHOLDS:
        over = {"match_threshold": thr, "match2_threshold": thr}
        Rt = R if thr == 0.6 else {s: [rescore(r, tnorm, over) for r in runs] for s, runs in groups.items()}
        f1s = {s: {n: float(f1_from(meeting_counts(Rt[s], n, uids).sum(0))) for n in MATCHERS} for s in SYSTEMS}
        res["thresholds"][str(thr)] = {"f1": f1s}
        for a, b in PRIMARY:
            cell = {n: paired_f1(meeting_counts(Rt[a], n, uids), meeting_counts(Rt[b], n, uids)) for n in MATCHERS}
            ok = all(c[3] > 0 or c[4] < 0 for c in cell.values())
            res["thresholds"][str(thr)][f"{a} - {b}"] = {n: dict(zip(("a", "b", "diff", "lo", "hi", "p"), c)) for n, c in cell.items()}
            rows.append([thr, f"{a} − {b}"] + [f"{c[2]:+.3f} [{c[3]:+.3f}, {c[4]:+.3f}]" for c in cell.values()]
                        + [("**" + (a if cell['match'][2] > 0 else b) + " better**") if ok else "no difference detected"])
        rows.append([thr, "F1 (`match` / `match2`)"] + [", ".join(f"{s.split('-')[0]} {f1s[s]['match']:.3f} / {f1s[s]['match2']:.3f}" for s in SYSTEMS), "", ""])
    L += table(["Threshold", "Comparison", "`match` A − B [95% CI]", "`match2` A − B [95% CI]", "Verdict"], rows) + [""]

    # 9. DEV vs TEST
    def group_means(path):
        out = defaultdict(lambda: defaultdict(list))
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for h, _ in COLS:
                    if r.get(h) not in (None, ""):
                        out[r["group"]][h].append(float(r[h]))
        return {g: {h: statistics.mean(v) for h, v in d.items()} for g, d in out.items()}
    dev, test = group_means(DEV_CSV), group_means(TEST_CSV)
    res["dev_vs_test"] = {"dev": dev, "test": test}
    L += ["## 9. DEV vs TEST, every metric of the main tables (RQ4)", "",
          "Means over the 3 runs of each split (`results/dev_final/systems.csv`, `results/test/systems.csv`). "
          "DEV was used for tuning, so DEV numbers are optimistic; TEST also has longer AMI series and is 80% AMI.", ""]
    rows = []
    for h, _ in COLS:
        if h in ("Pred", "Seconds"):
            fmt = lambda x: f"{x:.0f}"
        elif h == "Cost $":
            fmt = lambda x: f"{x:.3f}"
        else:
            fmt = lambda x: f"{x:.3f}" if h.startswith(("P", "R", "F1")) else f"{x:.2f}"
        cells = []
        for s in SYSTEMS:
            d0, t0 = dev.get(s, {}).get(h), test.get(s, {}).get(h)
            cells += [fmt(d0) if d0 is not None else "–", fmt(t0) if t0 is not None else "–",
                      ("+" if t0 - d0 >= 0 else "−") + fmt(abs(t0 - d0)) if d0 is not None and t0 is not None else "–"]
        rows.append([h] + cells)
    head = ["Metric"] + [f"{s.split('-')[0]} {x}" for s in SYSTEMS for x in ("DEV", "TEST", "Δ")]
    L += table(head, rows) + [""]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "analysis.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / "analysis.json").write_text(json.dumps(res, indent=2, default=float) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'analysis.md'} and {OUT / 'analysis.json'}")


if __name__ == "__main__":
    main()
