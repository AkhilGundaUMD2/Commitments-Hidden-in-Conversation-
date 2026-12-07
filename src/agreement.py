"""Inter-annotator agreement on the frozen first pass (annotator A vs annotator B).

    python -m src.agreement              # writes results/agreement/
    python -m src.agreement --boot 0     # skip bootstrap confidence intervals (faster)

Reads data/gold/annotations/<annotator>/{meetingbank,ami}/*.json and never changes them.
Records are paired per meeting with the same matcher used to score systems (src.match), so
commitment IDs are never compared. Before any comparison, evidence goes through the same
cleaning used to build the AMI transcripts (src.ami.clean), so quotes copied from raw QMSum
text still pair with quotes copied from data/ami/transcripts_txt/.

Outputs (results/agreement/):
    report.md          all numbers as tables, with provenance and notes for the paper
    metrics.json       the same numbers, machine-readable
    per_file.csv       one row per annotation file (MeetingBank meeting / AMI series)
    per_meeting.csv    one row per meeting
    pairs.csv          every matched A-B pair with both values of every field
    unmatched.csv      records only one annotator has
    format_report.md   format problems in each annotator's files (fix during adjudication)
    worksheets/        one adjudication worksheet per file
"""
import argparse
import csv
import json
import re
import subprocess
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml
from rapidfuzz import fuzz

from .ami import clean
from .match import grounding_score, match, norm
from .metrics import owner_f1, text_match
from .schema import Commitment

ANNOTATORS = {"A": "annotator_a", "B": "annotator_b"}
FORCES = ["suggestion", "intention", "conditional_promise", "firm_commitment"]
STATUSES = ["proposed", "active", "revised", "completed", "cancelled", "uncertain"]
OWNER_CATS = ["person_or_role", "ami_role", "team", "unknown"]
AMI_ROLES = {"project manager", "marketing", "user interface", "industrial designer"}
# Dropped before the relaxed owner comparison ("Councilmember Clark" == "Clark").
TITLES = {"councilmember", "councilman", "councilwoman", "council", "member", "president",
          "mr", "mrs", "ms", "dr", "chair", "chairman", "chairwoman", "vice", "mayor",
          "commissioner", "madam", "the"}
SWEEP = [0.5, 0.6, 0.7, 0.8]
QMSUM_RAW = re.compile(r"\{\w+\}|\s[.,?!;:]")
SPEAKER_LABEL = re.compile(r"Speaker \d+:|(Project Manager|Marketing|User Interface|Industrial Designer):")
# Fields shown as disagreements in the worksheets.
DIFF_FIELDS = ["owner", "action", "object", "commitment_force", "status", "uncertainty",
               "deadline", "condition", "revision_link"]


# ---------------------------------------------------------------- loading

@dataclass
class Rec:
    ann: str            # "A" or "B"
    file: str           # file stem: meeting ID (MeetingBank) or series (AMI)
    corpus: str         # "meetingbank" or "ami"
    idx: int            # position in the file
    c: Commitment       # evidence already cleaned
    raw_evidence: list  # evidence text as written by the annotator

    @property
    def key(self):
        return (self.c.commitment_id, self.c.version)

    @property
    def label(self):
        return f"{self.c.commitment_id} v{self.c.version}"


@dataclass
class Meeting:
    uid: str
    file: str
    corpus: str
    A: list = field(default_factory=list)
    B: list = field(default_factory=list)
    pairs: list = field(default_factory=list)   # (ia, ib, score, cmp)
    sweep: dict = field(default_factory=dict)   # threshold -> n matched


def read_text(p):
    return p.read_text(encoding="utf-8")


def load_file(path, ann, corpus, allowed, tnorm, cfg, probs):
    """Parse one annotation file. Format problems go to probs; usable records are returned."""
    name = path.name
    try:
        data = json.loads(path.read_bytes().decode("utf-8-sig"))
    except Exception as e:
        probs.append(f"{name}: invalid JSON ({e})")
        return []
    if not isinstance(data, list):
        probs.append(f"{name}: top level is not a list")
        return []
    recs, raw_style = [], 0
    for i, raw in enumerate(data):
        tag = f"{name} #{i} ({raw.get('uid') if isinstance(raw, dict) else '?'} "\
              f"{raw.get('commitment_id') if isinstance(raw, dict) else '?'} "\
              f"v{raw.get('version') if isinstance(raw, dict) else '?'})"
        try:
            c = Commitment.model_validate(raw)
        except Exception as e:
            probs.append(f"{tag}: schema error: {' '.join(str(e).split())[:200]}")
            continue
        if c.uid not in allowed:
            probs.append(f"{tag}: uid {c.uid!r} does not belong in this file")
            continue
        raw_ev = [e.text for e in c.evidence]
        if not raw_ev:
            probs.append(f"{tag}: no evidence")
        for e in c.evidence:
            e.text = clean(e.text)
        for t_raw, e in zip(raw_ev, c.evidence):
            if SPEAKER_LABEL.search(t_raw):
                probs.append(f"{tag}: evidence contains a speaker label")
            if corpus == "ami" and QMSUM_RAW.search(t_raw):
                raw_style += 1
            if grounding_score(e.text, tnorm[c.uid]) < cfg["grounding_threshold"]:
                probs.append(f"{tag}: quote not found in transcript: {t_raw[:80]!r}")
        if re.fullmatch(r"(?i)speaker\s*\d+", (c.owner or "").strip()):
            probs.append(f"{tag}: owner is a speaker label ({c.owner!r})")
        recs.append(Rec(ann, path.stem, corpus, i, c, raw_ev))
    if raw_style:
        probs.append(f"{name}: {raw_style} quotes copied from raw QMSum text ({{disfmarker}}, "
                     "'Yeah .'); they match after cleaning, but re-copy them from "
                     "data/ami/transcripts_txt/")
    # IDs and revision links (within the file; AMI links may cross meetings, never backwards).
    keys = Counter(r.key for r in recs)
    for k, n in keys.items():
        if n > 1:
            probs.append(f"{name}: duplicate commitment_id/version {k[0]} v{k[1]} (x{n})")
    order = {u: j for j, u in enumerate(sorted(allowed))}
    by_key = {r.key: r for r in recs}
    for r in recs:
        if r.c.revision_of:
            t = resolve(r, by_key)
            if t is None:
                probs.append(f"{name} {r.c.uid} {r.label}: revision_of {r.c.revision_of!r} not found")
            elif order[t.c.uid] > order[r.c.uid]:
                probs.append(f"{name} {r.c.uid} {r.label}: revision_of points to a later meeting")
    return recs


def resolve(rec, by_key):
    m = re.fullmatch(r"(.+)-v(\d+)", str(rec.c.revision_of or ""))
    return by_key.get((m.group(1), int(m.group(2)))) if m else None


# ---------------------------------------------------------------- comparing

def owner_core(s):
    toks = norm(s).split()
    core = [t for t in toks if t not in TITLES]
    return core or toks


def owner_relaxed(a, b):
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


def token_f1(a, b):
    ta, tb = Counter(norm(a).split()), Counter(norm(b).split())
    common = sum((ta & tb).values())
    if not ta and not tb:
        return 1.0
    if not common:
        return 0.0
    p, r = common / sum(tb.values()), common / sum(ta.values())
    return 2 * p * r / (p + r)


def compare(a, b, thr):
    """Field-by-field comparison of two matched records (Commitment objects)."""
    return {
        "owner": norm(a.owner) == norm(b.owner),
        "owner_relaxed": owner_relaxed(a.owner, b.owner),
        "owner_f1": owner_f1(a.owner, b.owner),
        "owner_cat": (owner_cat(a.owner), owner_cat(b.owner)),
        "action": text_match(a.action, b.action, thr),
        "object": text_match(a.object, b.object, thr),
        "action_object": text_match(f"{a.action} {a.object or ''}", f"{b.action} {b.object or ''}", thr),
        "commitment_force": a.commitment_force == b.commitment_force,
        "force_pair": (a.commitment_force, b.commitment_force),
        "status": a.status == b.status,
        "status_pair": (a.status, b.status),
        "uncertainty": a.uncertainty == b.uncertainty,
        "uncertainty_pair": (str(a.uncertainty).lower(), str(b.uncertainty).lower()),
        "deadline": text_match(a.deadline, b.deadline, thr),
        "deadline_present": (str(bool(a.deadline)).lower(), str(bool(b.deadline)).lower()),
        "condition": text_match(a.condition, b.condition, thr),
        "condition_present": (str(bool(a.condition)).lower(), str(bool(b.condition)).lower()),
        "is_revision": (str(bool(a.revision_of)).lower(), str(bool(b.revision_of)).lower()),
        "evidence_token_f1": token_f1(a.evidence_text, b.evidence_text),
    }


def kappa(pairs):
    """Cohen's kappa for two raters. None if undefined (no pairs, or one label everywhere)."""
    n = len(pairs)
    if not n:
        return None
    a = Counter(x for x, _ in pairs)
    b = Counter(y for _, y in pairs)
    po = sum(x == y for x, y in pairs) / n
    pe = sum(a[l] / n * b[l] / n for l in set(a) | set(b))
    return None if pe >= 1 else (po - pe) / (1 - pe)


def confusion(pairs, labels):
    labels = labels + sorted({l for p in pairs for l in p} - set(labels))
    return {"labels": labels,
            "matrix": [[sum(1 for x, y in pairs if x == ra and y == cb) for cb in labels] for ra in labels]}


def f1_from(m, na, nb):
    return 2 * m / (na + nb) if na + nb else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


# ---------------------------------------------------------------- aggregation

def aggregate(meetings, links=None):
    na = sum(len(m.A) for m in meetings)
    nb = sum(len(m.B) for m in meetings)
    nm = sum(len(m.pairs) for m in meetings)
    cmps = [p[3] for m in meetings for p in m.pairs]
    nonempty = [m for m in meetings if m.A or m.B]
    out = {
        "meetings": len(meetings),
        "meetings_both_empty": len(meetings) - len(nonempty),
        "records_A": na, "records_B": nb, "matched": nm,
        "f1_micro": f1_from(nm, na, nb),
        "f1_macro": mean(f1_from(len(m.pairs), len(m.A), len(m.B)) for m in nonempty),
        "coverage_A": nm / na if na else None,   # share of A's records that B also has
        "coverage_B": nm / nb if nb else None,   # share of B's records that A also has
        "f1_by_threshold": {
            str(t): f1_from(sum(m.sweep[t] for m in meetings), na, nb) for t in SWEEP},
        "pairs": len(cmps),
    }
    agree = {}
    for f in ["owner", "owner_relaxed", "action", "object", "action_object", "commitment_force",
              "status", "uncertainty", "deadline", "condition"]:
        agree[f] = mean(float(c[f]) for c in cmps)
    agree["owner_token_f1"] = mean(c["owner_f1"] for c in cmps)
    agree["evidence_token_f1"] = mean(c["evidence_token_f1"] for c in cmps)
    out["agreement"] = agree
    pair_fields = {"commitment_force": "force_pair", "status": "status_pair",
                   "uncertainty": "uncertainty_pair", "owner_category": "owner_cat",
                   "deadline_present": "deadline_present", "condition_present": "condition_present",
                   "is_revision": "is_revision"}
    out["kappa"] = {k: kappa([c[v] for c in cmps]) for k, v in pair_fields.items()}
    out["confusion"] = {
        "commitment_force": confusion([c["force_pair"] for c in cmps], FORCES),
        "status": confusion([c["status_pair"] for c in cmps], STATUSES),
        "uncertainty": confusion([c["uncertainty_pair"] for c in cmps], ["false", "true"]),
        "owner_category": confusion([c["owner_cat"] for c in cmps], OWNER_CATS),
        "deadline_present": confusion([c["deadline_present"] for c in cmps], ["false", "true"]),
    }
    if links is not None:
        la, lb, lg = (sum(l[k] for l in links) for k in ("links_A", "links_B", "links_agree"))
        out["revision_links"] = {"links_A": la, "links_B": lb, "links_agree": lg,
                                 "link_f1": f1_from(lg, la, lb),
                                 "cross_meeting_A": sum(l["cross_A"] for l in links),
                                 "cross_meeting_B": sum(l["cross_B"] for l in links)}
    return out


def bootstrap(meetings, n, seed):
    """95% CIs by resampling meetings (clusters) with replacement."""
    if not n or not meetings:
        return {}
    rng = np.random.default_rng(seed)
    stats = defaultdict(list)
    for _ in range(n):
        sample = [meetings[i] for i in rng.integers(0, len(meetings), len(meetings))]
        na = sum(len(m.A) for m in sample)
        nb = sum(len(m.B) for m in sample)
        nm = sum(len(m.pairs) for m in sample)
        f = f1_from(nm, na, nb)
        if f is not None:
            stats["f1_micro"].append(f)
        cmps = [p[3] for m in sample for p in m.pairs]
        for k, v in (("kappa_force", "force_pair"), ("kappa_status", "status_pair"),
                     ("kappa_uncertainty", "uncertainty_pair")):
            kv = kappa([c[v] for c in cmps])
            if kv is not None:
                stats[k].append(kv)
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
            for k, v in stats.items() if v}


def link_stats(recs_a, recs_b, partner):
    """Revision-link agreement for one file. partner maps id(A rec) <-> id(B rec)."""
    ka = {r.key: r for r in recs_a}
    kb = {r.key: r for r in recs_b}
    out = {"links_A": 0, "links_B": 0, "links_agree": 0, "cross_A": 0, "cross_B": 0}
    for r in recs_a:
        t = resolve(r, ka) if r.c.revision_of else None
        if t:
            out["links_A"] += 1
            out["cross_A"] += t.c.uid != r.c.uid
            rb, tb = partner.get(id(r)), partner.get(id(t))
            if rb and tb and resolve(rb, kb) is tb:
                out["links_agree"] += 1
    for r in recs_b:
        t = resolve(r, kb) if r.c.revision_of else None
        if t:
            out["links_B"] += 1
            out["cross_B"] += t.c.uid != r.c.uid
    return out


def describe(recs, n_meetings):
    """Descriptive statistics of one annotator's labels (dataset table in the paper)."""
    n = len(recs)
    if not n:
        return {"records": 0}
    per_file = defaultdict(list)
    for r in recs:
        per_file[r.file].append(r)
    chains = Counter((r.file, r.c.commitment_id) for r in recs)
    return {
        "meetings": n_meetings,
        "records": n,
        "commitments": len(chains),
        "revision_records": sum(1 for r in recs if r.c.revision_of),
        "commitments_with_revisions": sum(1 for v in chains.values() if v > 1),
        "max_versions": max(chains.values()),
        "records_per_meeting": n / n_meetings if n_meetings else None,
        "force": dict(Counter(r.c.commitment_force for r in recs)),
        "status": dict(Counter(r.c.status for r in recs)),
        "owner_category": dict(Counter(owner_cat(r.c.owner) for r in recs)),
        "uncertainty_rate": sum(r.c.uncertainty for r in recs) / n,
        "deadline_rate": sum(bool(r.c.deadline) for r in recs) / n,
        "condition_rate": sum(bool(r.c.condition) for r in recs) / n,
        "evidence_spans_per_record": sum(len(r.c.evidence) for r in recs) / n,
        "evidence_words_per_record": sum(len(r.c.evidence_text.split()) for r in recs) / n,
    }


# ---------------------------------------------------------------- output helpers

def fmt(x, nd=3):
    if x is None:
        return "–"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def ci(x, b, key):
    return f"{fmt(x)} [{fmt(b[key][0])}, {fmt(b[key][1])}]" if key in b else fmt(x)


def cell(s, n=None):
    s = " ".join(str(s if s is not None else "null").split()).replace("|", "\\|")
    return s if n is None or len(s) <= n else s[: n - 1] + "…"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(fmt(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def conf_table(cm):
    labs = cm["labels"]
    rows = [[f"**A: {l}**"] + row for l, row in zip(labs, cm["matrix"])]
    return table(["A \\ B"] + [f"B: {l}" for l in labs], rows)


def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def rec_fields(r):
    c = r.c
    return {"id": r.label, "uid": c.uid, "owner": c.owner, "action": c.action, "object": c.object,
            "commitment_force": c.commitment_force, "status": c.status, "uncertainty": c.uncertainty,
            "deadline": c.deadline, "condition": c.condition, "revision_of": c.revision_of,
            "evidence": " / ".join(r.raw_evidence)}


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--annotations", default="data/gold/annotations")
    ap.add_argument("--out", default="results/agreement")
    ap.add_argument("--tag", default="first-pass", help="git tag of the frozen first pass")
    ap.add_argument("--boot", type=int, default=2000, help="bootstrap resamples (0 = off)")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text())
    thr_match = cfg.get("match_threshold", 0.6)
    ev_w = cfg.get("evidence_weight", 0.6)
    thr_text = cfg.get("text_threshold", 80)
    cfg.setdefault("grounding_threshold", 90)

    mb_dir, ami_dir = Path("data/meetingbank/transcripts_txt"), Path("data/ami/transcripts_txt")
    series = json.loads(read_text(Path("data/ami/series.json")))
    files = [("meetingbank", p.stem, [p.stem]) for p in sorted(mb_dir.glob("*.txt"))]
    files += [("ami", s, ms) for s, ms in series.items()]
    tnorm = {p.stem: norm(read_text(p)) for d in (mb_dir, ami_dir) for p in d.glob("*.txt")}

    # Load both annotators.
    recs = {a: {} for a in ANNOTATORS}
    probs = {a: [] for a in ANNOTATORS}
    missing = {a: [] for a in ANNOTATORS}
    for a, folder in ANNOTATORS.items():
        for corpus, stem, allowed in files:
            p = Path(args.annotations) / folder / corpus / f"{stem}.json"
            if not p.exists():
                missing[a].append(f"{corpus}/{stem}.json")
                continue
            recs[a][stem] = load_file(p, a, corpus, set(allowed), tnorm, cfg, probs[a])

    # Pair records meeting by meeting.
    meetings, links, partner = [], {}, {}
    for corpus, stem, allowed in files:
        if stem not in recs["A"] or stem not in recs["B"]:
            continue
        for uid in allowed:
            m = Meeting(uid, stem, corpus,
                        [r for r in recs["A"][stem] if r.c.uid == uid],
                        [r for r in recs["B"][stem] if r.c.uid == uid])
            ca, cb = [r.c for r in m.A], [r.c for r in m.B]
            for t in SWEEP:
                m.sweep[t] = len(match(cb, ca, t, ev_w))
            for ib, ia, sc in match(cb, ca, thr_match, ev_w):
                m.pairs.append((ia, ib, sc, compare(m.A[ia].c, m.B[ib].c, thr_text)))
                partner[id(m.A[ia])], partner[id(m.B[ib])] = m.B[ib], m.A[ia]
            meetings.append(m)
        links[stem] = link_stats(recs["A"][stem], recs["B"][stem], partner)

    # Link agreement per pair (used in worksheets and pairs.csv).
    def link_agree(ra, rb):
        if not ra.c.revision_of and not rb.c.revision_of:
            return True
        ta = resolve(ra, {r.key: r for r in recs["A"][ra.file]})
        tb = resolve(rb, {r.key: r for r in recs["B"][rb.file]})
        return bool(ta and tb and partner.get(id(ta)) is tb)

    for m in meetings:
        for ia, ib, sc, c in m.pairs:
            c["revision_link"] = link_agree(m.A[ia], m.B[ib])

    # Aggregate: overall, per corpus, per file, per meeting.
    by_corpus = {k: [m for m in meetings if m.corpus == k] for k in ("meetingbank", "ami")}
    scopes = {"overall": meetings, **by_corpus}
    scope_links = {"overall": list(links.values()),
                   **{k: [links[s] for c, s, _ in files if c == k and s in links] for k in by_corpus}}
    results = {k: aggregate(v, scope_links[k]) for k, v in scopes.items()}
    boots = {k: bootstrap(v, args.boot, args.seed) for k, v in scopes.items()}
    for k in results:
        results[k]["ci95"] = boots[k]
    per_file = {}
    for corpus, stem, _ in files:
        ms = [m for m in meetings if m.file == stem]
        if ms:
            per_file[stem] = {"corpus": corpus, **aggregate(ms, [links[stem]])}
    per_meeting = {m.uid: {"file": m.file, "corpus": m.corpus, **aggregate([m])} for m in meetings}
    describe_out = {
        a: {k: describe([r for s in recs[a].values() for r in s if k == "overall" or r.corpus == k],
                        len([m for m in meetings if k == "overall" or m.corpus == k]))
            for k in ("overall", "meetingbank", "ami")}
        for a in ANNOTATORS}

    head = git("rev-parse", "--short", "HEAD")
    tag = git("rev-parse", "--short", f"{args.tag}^{{commit}}")
    changed = git("diff", "--name-only", args.tag, "--", args.annotations) if tag else None
    untracked = git("ls-files", "--others", "--exclude-standard", "--", args.annotations)
    provenance = {
        "generated": time.strftime("%Y-%m-%d %H:%M"),
        "command": "python -m src.agreement " + " ".join(
            f"--{k} {v}" for k, v in vars(args).items() if v != ap.get_default(k)),
        "head_commit": head, "first_pass_tag": args.tag, "first_pass_commit": tag,
        "annotations_match_tag": (changed == "" and not untracked) if tag else None,
        "match_threshold": thr_match, "evidence_weight": ev_w, "text_threshold": thr_text,
        "grounding_threshold": cfg["grounding_threshold"],
        "bootstrap_resamples": args.boot, "seed": args.seed,
        "annotators": ANNOTATORS,
    }

    out = Path(args.out)
    (out / "worksheets").mkdir(parents=True, exist_ok=True)
    for old in (out / "worksheets").glob("*.md"):
        old.unlink()
    metrics = {"provenance": provenance, "summary": results, "annotators": describe_out,
               "format_problems": {a: {"missing_files": missing[a], "problems": probs[a]} for a in ANNOTATORS},
               "per_file": per_file, "per_meeting": per_meeting}
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    write_csvs(out, per_file, per_meeting, meetings, recs)
    write_format_report(out, probs, missing, provenance)
    write_worksheets(out, files, meetings, recs, probs, links, per_file, provenance)
    write_report(out, provenance, results, describe_out, per_file, per_meeting, probs, missing)

    o = results["overall"]
    print(f"Results written to {out}")
    print(f"  A {o['records_A']} records, B {o['records_B']}, matched {o['matched']}, "
          f"F1 {fmt(o['f1_micro'])}, kappa force {fmt(o['kappa']['commitment_force'])}, "
          f"status {fmt(o['kappa']['status'])}")
    if provenance["annotations_match_tag"] is False:
        print(f"  WARNING: annotations differ from tag {args.tag}; numbers are not the frozen first pass")


def write_csvs(out, per_file, per_meeting, meetings, recs):
    cols = ["records_A", "records_B", "matched", "f1_micro", "coverage_A", "coverage_B", "pairs"]
    afields = ["owner", "owner_relaxed", "action", "object", "commitment_force", "status",
               "uncertainty", "deadline", "condition"]
    kfields = ["commitment_force", "status", "uncertainty"]

    def row(d):
        r = [d.get(c) for c in cols] + [d["agreement"][f] for f in afields] + [d["kappa"][f] for f in kfields]
        return [round(x, 4) if isinstance(x, float) else x for x in r]

    header = cols + [f"agree_{f}" for f in afields] + [f"kappa_{f}" for f in kfields]
    with open(out / "per_file.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "corpus", "meetings"] + header + ["links_A", "links_B", "links_agree", "link_f1"])
        for stem, d in per_file.items():
            rl = d["revision_links"]
            w.writerow([stem, d["corpus"], d["meetings"]] + row(d) +
                       [rl["links_A"], rl["links_B"], rl["links_agree"], rl["link_f1"]])
    with open(out / "per_meeting.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["meeting", "file", "corpus"] + header)
        for uid, d in per_meeting.items():
            w.writerow([uid, d["file"], d["corpus"]] + row(d))
    fields = ["owner", "action", "object", "commitment_force", "status", "uncertainty",
              "deadline", "condition", "revision_of", "evidence"]
    with open(out / "pairs.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "meeting", "A_id", "B_id", "match_score"] +
                   [f"{s}_{f}" for f in fields for s in ("A", "B")] +
                   [f"same_{f}" for f in DIFF_FIELDS] + ["owner_relaxed", "evidence_token_f1"])
        for m in meetings:
            for ia, ib, sc, c in m.pairs:
                fa, fb = rec_fields(m.A[ia]), rec_fields(m.B[ib])
                w.writerow([m.file, m.uid, fa["id"], fb["id"], round(sc, 3)] +
                           [x[f] for f in fields for x in (fa, fb)] +
                           [c[f] for f in DIFF_FIELDS] + [c["owner_relaxed"], round(c["evidence_token_f1"], 3)])
    with open(out / "unmatched.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["annotator", "file", "meeting", "id"] + fields)
        for m in meetings:
            got_a = {p[0] for p in m.pairs}
            got_b = {p[1] for p in m.pairs}
            for a, rs, got in (("A", m.A, got_a), ("B", m.B, got_b)):
                for i, r in enumerate(rs):
                    if i not in got:
                        f = rec_fields(r)
                        w.writerow([a, m.file, m.uid, f["id"]] + [f[k] for k in fields])


def write_format_report(out, probs, missing, prov):
    lines = ["# Format problems in the first pass", "",
             f"First pass: tag `{prov['first_pass_tag']}` ({prov['first_pass_commit']}). "
             "Fix these in the adjudicated files, not in `annotations/` (the first pass stays frozen).", ""]
    for a, folder in ANNOTATORS.items():
        lines += [f"## Annotator {a} (`{folder}`): {len(probs[a]) + len(missing[a])} problems", ""]
        lines += [f"- missing file: {m}" for m in missing[a]]
        lines += [f"- {p}" for p in probs[a]] or ["- none"]
        lines.append("")
    (out / "format_report.md").write_text("\n".join(lines), encoding="utf-8")


def write_worksheets(out, files, meetings, recs, probs, links, per_file, prov):
    label = {"owner": "owner", "action": "action", "object": "object", "commitment_force": "force",
             "status": "status", "uncertainty": "uncertainty", "deadline": "deadline",
             "condition": "condition", "revision_link": "revision_of"}
    value = {"revision_link": "revision_of", "condition": "condition"}

    def brief(r):
        c = r.c
        bits = [f"owner: {c.owner}", f"{c.action} / {c.object}", c.commitment_force, c.status]
        if c.deadline:
            bits.append(f"deadline: {c.deadline}")
        if c.condition:
            bits.append(f"condition: {c.condition}")
        if c.uncertainty:
            bits.append("uncertain")
        if c.revision_of:
            bits.append(f"revision_of: {c.revision_of}")
        return " · ".join(cell(b) for b in bits)

    def quote(r):
        return "> " + cell(" / ".join(r.raw_evidence), 600)

    for corpus, stem, allowed in files:
        if stem not in per_file:
            continue
        d = per_file[stem]
        L = [f"# Adjudication worksheet: {stem}", "",
             f"{'AMI series' if corpus == 'ami' else 'MeetingBank meeting'}. First pass: tag "
             f"`{prov['first_pass_tag']}` ({prov['first_pass_commit']}). A = annotator_a, B = annotator_b.",
             f"Records: A {d['records_A']}, B {d['records_B']} · matched {d['matched']} · "
             f"F1 {fmt(d['f1_micro'])} · revision links: A {d['revision_links']['links_A']}, "
             f"B {d['revision_links']['links_B']}, same {d['revision_links']['links_agree']}", "",
             "Pairs were found automatically by evidence and action/object similarity. If a pair is "
             "wrong (two different commitments), treat both as single-annotator records.", ""]
        fp = [f"- {a}: {p}" for a in ANNOTATORS for p in probs[a] if p.startswith(f"{stem}.json")]
        L += ["## Format problems to fix", ""] + (fp or ["- none"]) + [""]
        for m in [m for m in meetings if m.file == stem]:
            differ = [p for p in m.pairs if not all(p[3][f] for f in DIFF_FIELDS)]
            agreed = [p for p in m.pairs if all(p[3][f] for f in DIFF_FIELDS)]
            only_a = [r for i, r in enumerate(m.A) if i not in {p[0] for p in m.pairs}]
            only_b = [r for i, r in enumerate(m.B) if i not in {p[1] for p in m.pairs}]
            if corpus == "ami":
                L += [f"## {m.uid}", ""]
            L += [f"A {len(m.A)} · B {len(m.B)} · matched {len(m.pairs)} "
                  f"({len(agreed)} agree, {len(differ)} differ) · only A {len(only_a)} · only B {len(only_b)}", ""]
            L += [f"### Matched, fields differ ({len(differ)})", ""]
            for ia, ib, sc, c in differ:
                ra, rb = m.A[ia], m.B[ib]
                L += [f"**A {ra.label} ↔ B {rb.label}** (pair score {sc:.2f})", "",
                      "| field | A | B |", "|---|---|---|"]
                for f in DIFF_FIELDS:
                    if not c[f]:
                        key = value.get(f, f)
                        L.append(f"| {label[f]} | {cell(getattr(ra.c, key))} | {cell(getattr(rb.c, key))} |")
                L += ["", f"A: {brief(ra)}", "", quote(ra), "", f"B: {brief(rb)}", "", quote(rb), ""]
            L += [f"### Only A ({len(only_a)})", ""]
            for r in only_a:
                L += [f"- **A {r.label}** · {brief(r)}", "", "  " + quote(r), ""]
            L += [f"### Only B ({len(only_b)})", ""]
            for r in only_b:
                L += [f"- **B {r.label}** · {brief(r)}", "", "  " + quote(r), ""]
            L += [f"### Agreed ({len(agreed)})", ""]
            for ia, ib, sc, c in agreed:
                ra, rb = m.A[ia], m.B[ib]
                L.append(f"- A {ra.label} ↔ B {rb.label}: {cell(ra.c.owner)} · "
                         f"{cell(ra.c.action)} / {cell(ra.c.object)}")
            L.append("")
        (out / "worksheets" / f"{stem}.md").write_text("\n".join(L), encoding="utf-8")


def write_report(out, prov, res, desc, per_file, per_meeting, probs, missing):
    names = [("overall", "Overall"), ("meetingbank", "MeetingBank"), ("ami", "AMI")]
    L = ["# Inter-annotator agreement: first pass", "",
         "Two annotators (A, B) labeled all 25 meetings (13 MeetingBank, 12 AMI in 3 series) "
         "independently. These numbers compare their first passes, before adjudication.", "",
         "## Provenance", "",
         f"- Generated {prov['generated']} with `{prov['command']}`",
         f"- First pass: tag `{prov['first_pass_tag']}` = commit `{prov['first_pass_commit']}`; "
         f"annotation files identical to the tag: **{prov['annotations_match_tag']}**",
         f"- Code at commit `{prov['head_commit']}` (plus any uncommitted changes)",
         f"- Matching: same matcher as system scoring (`src/match.py`): pair score = "
         f"{prov['evidence_weight']} × evidence similarity + {1 - prov['evidence_weight']:.1f} × "
         f"action/object similarity, one-to-one per meeting, threshold {prov['match_threshold']}",
         f"- Text fields (action, object, deadline, condition) agree if fuzzy token-set similarity "
         f"≥ {prov['text_threshold']} (both empty also agrees); evidence cleaned with `src.ami.clean` first",
         f"- 95% CIs: bootstrap over meetings, {prov['bootstrap_resamples']} resamples, seed {prov['seed']}",
         "", "## 1. Record-level agreement (did both annotators find the same commitments?)", "",
         "F1 = 2 × matched / (records A + records B). It is symmetric and needs no count of "
         "non-commitments, which is why it is used instead of κ for span-style annotation "
         "(Hripcsak & Rothschild, 2005). Coverage A = share of A's records that B also has.", ""]
    rows = []
    for k, n in names:
        r = res[k]
        rows.append([n, r["meetings"], r["records_A"], r["records_B"], r["matched"],
                     ci(r["f1_micro"], r["ci95"], "f1_micro"), r["f1_macro"], r["coverage_A"], r["coverage_B"]])
    L += [table(["", "meetings", "A", "B", "matched", "F1 micro [95% CI]", "F1 macro", "coverage A",
                 "coverage B"], rows), ""]
    L += ["**Sensitivity to the match threshold** (F1 micro):", "",
          table(["threshold"] + [n for _, n in names],
                [[t] + [res[k]["f1_by_threshold"][str(t)] for k, _ in names] for t in SWEEP]), ""]

    L += ["## 2. Field agreement on matched pairs", "",
          "Percent agreement, and Cohen's κ for the categorical fields.", ""]
    fields = [("commitment_force", "force", "commitment_force"), ("status", "status", "status"),
              ("uncertainty", "uncertainty", "uncertainty"), ("owner", "owner (exact)", None),
              ("owner_relaxed", "owner (relaxed)", None), ("owner_token_f1", "owner token F1", None),
              ("action", "action", None), ("object", "object", None),
              ("action_object", "action + object", None), ("deadline", "deadline", None),
              ("condition", "condition", None), ("evidence_token_f1", "evidence token F1", None)]
    rows = [["matched pairs"] + [res[k]["pairs"] for k, _ in names]]
    for f, n, kk in fields:
        row = [n]
        for k, _ in names:
            a = res[k]["agreement"][f]
            if kk:
                key = {"commitment_force": "kappa_force", "status": "kappa_status",
                       "uncertainty": "kappa_uncertainty"}[kk]
                row.append(f"{fmt(a)} (κ {ci(res[k]['kappa'][kk], res[k]['ci95'], key)})")
            else:
                row.append(a)
        rows.append(row)
    L += [table([""] + [n for _, n in names], rows), ""]
    L += ["Other κ values (presence/category agreement on matched pairs):", "",
          table(["", *[n for _, n in names]],
                [[lab] + [res[k]["kappa"][f] for k, _ in names] for f, lab in
                 [("owner_category", "owner category (person/role, AMI role, team, unknown)"),
                  ("deadline_present", "deadline given or not"),
                  ("condition_present", "condition given or not"),
                  ("is_revision", "record is a revision or not")]]), ""]
    L += ["Owner (relaxed): equal after dropping titles and case, one name contains the other "
          "(\"Lisa\" / \"Lisa Gallegos\"), or spelling similarity ≥ 90 (\"Desai\" / \"Desair\").", ""]

    L += ["## 3. Revisions", ""]
    rows = []
    for k, n in names:
        rl = res[k]["revision_links"]
        rows.append([n, rl["links_A"], rl["links_B"], rl["links_agree"], rl["link_f1"],
                     rl["cross_meeting_A"], rl["cross_meeting_B"]])
    L += [table(["", "links A", "links B", "same link", "link F1", "cross-meeting A",
                 "cross-meeting B"], rows), "",
          "A link counts as the same when both revision records are matched to each other and the "
          "records they revise are matched to each other.", ""]

    L += ["## 4. Confusion matrices (overall, matched pairs; rows = A, columns = B)", ""]
    for f, n in [("commitment_force", "Force"), ("status", "Status"), ("uncertainty", "Uncertainty"),
                 ("owner_category", "Owner category"), ("deadline_present", "Deadline given")]:
        L += [f"**{n}**", "", conf_table(res["overall"]["confusion"][f]), ""]

    L += ["## 5. Each annotator's labels", ""]
    stat_rows = [("meetings", "meetings"), ("records", "records"), ("commitments", "commitments (distinct IDs)"),
                 ("revision_records", "revision records"), ("commitments_with_revisions", "commitments revised"),
                 ("max_versions", "max versions of one commitment"), ("records_per_meeting", "records per meeting"),
                 ("uncertainty_rate", "uncertainty = true"), ("deadline_rate", "has deadline"),
                 ("condition_rate", "has condition"), ("evidence_spans_per_record", "evidence spans per record"),
                 ("evidence_words_per_record", "evidence words per record")]
    cols = [(a, k) for k, _ in names for a in ANNOTATORS]
    L += [table([""] + [f"{n} {a}" for k, n in names for a in ANNOTATORS],
                [[lab] + [desc[a][k].get(f) for a, k in cols] for f, lab in stat_rows]), ""]
    for f, labels in [("force", FORCES), ("status", STATUSES), ("owner_category", OWNER_CATS)]:
        L += [f"**{f.replace('_', ' ').capitalize()} distribution** (records)", "",
              table([""] + [f"{n} {a}" for k, n in names for a in ANNOTATORS],
                    [[l] + [desc[a][k].get(f, {}).get(l, 0) for a, k in cols] for l in labels]), ""]

    L += ["## 6. Per file", "",
          "κ on a single file rests on few pairs; read it with the pair count.", ""]
    rows = [[s, d["corpus"], d["records_A"], d["records_B"], d["matched"], d["f1_micro"],
             d["agreement"]["commitment_force"], d["kappa"]["commitment_force"],
             d["agreement"]["status"], d["kappa"]["status"], d["agreement"]["owner_relaxed"],
             d["revision_links"]["link_f1"]] for s, d in per_file.items()]
    L += [table(["file", "corpus", "A", "B", "matched", "F1", "force agree", "force κ",
                 "status agree", "status κ", "owner agree (relaxed)", "link F1"], rows), ""]
    L += ["## 7. Per meeting", ""]
    rows = [[u, d["records_A"], d["records_B"], d["matched"], d["f1_micro"],
             d["agreement"]["commitment_force"], d["agreement"]["status"]] for u, d in per_meeting.items()]
    L += [table(["meeting", "A", "B", "matched", "F1", "force agree", "status agree"], rows), ""]

    L += ["## 8. Notes for the paper", "",
          "- Report these first-pass numbers as they are; gold is the adjudicated version.",
          "- Calibration was skipped, and the labeling rules are finalized after adjudication, so "
          "agreement on deadline and uncertainty reflects rules that were still open.",
          f"- Format problems (fixed during adjudication): A {len(probs['A']) + len(missing['A'])}, "
          f"B {len(probs['B']) + len(missing['B'])}; see `format_report.md`.",
          "- Cite: Cohen (1960) for κ; Hripcsak & Rothschild (2005) for F1 as an agreement measure.", ""]
    (out / "report.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
