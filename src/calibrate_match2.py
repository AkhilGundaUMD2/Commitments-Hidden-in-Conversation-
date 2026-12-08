"""Calibrate match2 on human data, before any system output is seen.

    python -m src.calibrate_match2        # writes results/match2_calibration/

Reference: the two annotators' first passes (tag `first-pass`), paired meeting by meeting with
the evidence matcher (src.match), exactly as in src.agreement. Both annotators quote the
transcript verbatim, so evidence pairing is reliable there. For every match2 setting (owner
weight x threshold) we measure how well match2, which never looks at evidence, reproduces
those pairs (pair-level precision / recall / F1). The best setting becomes the default.

Also reports inter-annotator record F1 under match2 next to the evidence matcher, as a
robustness check for the agreement numbers.
"""
import argparse
import csv
import json
from pathlib import Path

import yaml

from .agreement import ANNOTATORS, load_file, read_text
from .match import match, norm
from .match2 import match2

WEIGHTS = [0.2, 0.3, 0.4, 0.5]
THRESHOLDS = [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9]


def prf(tp, n_pred, n_ref):
    p = tp / n_pred if n_pred else 0.0
    r = tp / n_ref if n_ref else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--annotations", default="data/gold/annotations")
    ap.add_argument("--out", default="results/match2_calibration")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    cfg.setdefault("grounding_threshold", 90)
    thr, ev_w = cfg.get("match_threshold", 0.6), cfg.get("evidence_weight", 0.6)

    mb_dir, ami_dir = Path("data/meetingbank/transcripts_txt"), Path("data/ami/transcripts_txt")
    series = json.loads(read_text(Path("data/ami/series.json")))
    files = [("meetingbank", p.stem, [p.stem]) for p in sorted(mb_dir.glob("*.txt"))]
    files += [("ami", s, ms) for s, ms in series.items()]
    tnorm = {p.stem: norm(read_text(p)) for d in (mb_dir, ami_dir) for p in d.glob("*.txt")}

    # Meetings with both annotators' records (evidence cleaned as in src.agreement).
    meetings = []
    for corpus, stem, allowed in files:
        recs = {}
        for a, folder in ANNOTATORS.items():
            p = Path(args.annotations) / folder / corpus / f"{stem}.json"
            recs[a] = load_file(p, a, corpus, set(allowed), tnorm, cfg, []) if p.exists() else None
        if recs["A"] is None or recs["B"] is None:
            continue
        for u in allowed:
            A = [r.c for r in recs["A"] if r.c.uid == u]
            B = [r.c for r in recs["B"] if r.c.uid == u]
            ref = {(ib, ia) for ib, ia, _ in match(B, A, thr, ev_w)}
            meetings.append({"uid": u, "corpus": corpus, "A": A, "B": B, "ref": ref})

    n_ref = sum(len(m["ref"]) for m in meetings)
    grid = []
    for w in WEIGHTS:
        for t in THRESHOLDS:
            row = {"owner_weight": w, "threshold": t}
            for corpus in ("all", "meetingbank", "ami"):
                ms = [m for m in meetings if corpus == "all" or m["corpus"] == corpus]
                tp = n_pred = n_r = matched = na = nb = 0
                for m in ms:
                    pairs = {(ib, ia) for ib, ia, _ in match2(m["B"], m["A"], t, w)}
                    tp += len(pairs & m["ref"])
                    n_pred += len(pairs)
                    n_r += len(m["ref"])
                    matched += len(pairs)
                    na, nb = na + len(m["A"]), nb + len(m["B"])
                p, r, f = prf(tp, n_pred, n_r)
                row[f"{corpus}_pair_precision"] = round(p, 3)
                row[f"{corpus}_pair_recall"] = round(r, 3)
                row[f"{corpus}_pair_f1"] = round(f, 3)
                row[f"{corpus}_record_f1_AB"] = round(2 * matched / (na + nb), 3) if na + nb else None
            grid.append(row)

    # Best setting: highest pair F1 overall; ties go to the higher threshold (fewer wrong pairs).
    best = max(grid, key=lambda r: (r["all_pair_f1"], r["threshold"], -r["owner_weight"]))
    ref_f1 = {}
    for corpus in ("all", "meetingbank", "ami"):
        ms = [m for m in meetings if corpus == "all" or m["corpus"] == corpus]
        na, nb = sum(len(m["A"]) for m in ms), sum(len(m["B"]) for m in ms)
        ref_f1[corpus] = round(2 * sum(len(m["ref"]) for m in ms) / (na + nb), 3)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "grid.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(grid[0]))
        w.writeheader()
        w.writerows(grid)
    (out / "metrics.json").write_text(json.dumps({
        "reference": {"matcher": "src.match", "threshold": thr, "evidence_weight": ev_w,
                      "meetings": len(meetings), "reference_pairs": n_ref, "record_f1_AB": ref_f1},
        "best": best, "grid": grid}, indent=2) + "\n", encoding="utf-8")

    L = ["# match2 calibration", "",
         "Made by `python -m src.calibrate_match2`; do not edit by hand.", "",
         "match2 pairs records by owner + action + object and ignores evidence (see `src/match2.py`). "
         "Its settings were chosen on human data before any system output was seen: the two "
         "annotators' first passes (tag `first-pass`), paired meeting by meeting with the evidence "
         "matcher (`src.match`, threshold "
         f"{thr}, evidence weight {ev_w}), are the reference. Both annotators quote the transcript "
         "verbatim, so evidence pairing is reliable there. For each setting we measure how well "
         "match2 reproduces those pairs.", "",
         f"Reference: {len(meetings)} meetings, {n_ref} pairs.", "",
         "## Chosen setting", "",
         f"**owner weight {best['owner_weight']}, threshold {best['threshold']}**: pair precision "
         f"{best['all_pair_precision']}, recall {best['all_pair_recall']}, F1 {best['all_pair_f1']} "
         f"(MeetingBank F1 {best['meetingbank_pair_f1']}, AMI F1 {best['ami_pair_f1']}).", "",
         "## Inter-annotator record F1 under each matcher (robustness check)", "",
         "| Matcher | All | MeetingBank | AMI |", "|---|---|---|---|",
         f"| evidence (`src.match`) | {ref_f1['all']} | {ref_f1['meetingbank']} | {ref_f1['ami']} |",
         f"| content (`match2`, chosen setting) | {best['all_record_f1_AB']} | "
         f"{best['meetingbank_record_f1_AB']} | {best['ami_record_f1_AB']} |", "",
         "## Grid (pair F1 against the reference, all meetings)", "",
         "| owner weight \\ threshold | " + " | ".join(str(t) for t in THRESHOLDS) + " |",
         "|---|" + "---|" * len(THRESHOLDS)]
    for wt in WEIGHTS:
        cells = []
        for t in THRESHOLDS:
            r = next(x for x in grid if x["owner_weight"] == wt and x["threshold"] == t)
            v = f"{r['all_pair_f1']:.3f}"
            cells.append(f"**{v}**" if r is best else v)
        L.append(f"| {wt} | " + " | ".join(cells) + " |")
    L += ["", "Precision and recall per setting and per corpus are in `grid.csv`.", "",
          "## Caveats", "",
          "- The reference is itself automatic. Pairs that score 0.6-0.7 under the evidence matcher "
          "are sometimes two different commitments (see `results/agreement/report.md`).",
          "- The setting was not re-checked by people on system output (decided Dec 8): it was frozen "
          "before TEST as set here, and the paper reports both matchers."]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"best: owner_weight {best['owner_weight']}, threshold {best['threshold']}, "
          f"pair F1 {best['all_pair_f1']} (P {best['all_pair_precision']}, R {best['all_pair_recall']})")
    print(f"A-B record F1: evidence {ref_f1['all']}, match2 {best['all_record_f1_AB']}")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
