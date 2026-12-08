"""H5: a human check of match2 on borderline pairs.

match2 (owner + action + object, no evidence) was calibrated on the annotators' first passes. H5
checks it on system output: a person says whether each borderline pair (match2 score within 0.1
of the threshold) is the same commitment, without seeing the matcher's decision.

    python -m src.h5 build results/dev_final/systems.json   # worksheet from these runs
    (fill in same_commitment with y or n in results/h5/worksheet.csv)
    python -m src.h5 score                                  # results/h5/report.md

build reads the `borderline_match2.csv` of every run in the spec's groups (src.compare_runs
format), removes duplicates (the same prediction text paired with the same gold record), shuffles
the rows (seed 0) and writes:
    worksheet.csv  what the person sees: both records and their evidence, no scores
    key.csv        per row: match2 score, both matchers' decisions, the runs it came from
score joins them and reports how often each matcher agrees with the person.
"""
import argparse
import csv
import json
import random
from pathlib import Path

OUT = Path("results/h5")
SHOW = ["row", "document", "meeting", "pred_owner", "pred_action_object", "pred_evidence",
        "gold_id", "gold_owner", "gold_action_object", "gold_evidence", "same_commitment"]
KEY = ["row", "match2_score", "match2_pairs_it", "evidence_matcher_pairs_it", "runs"]


def build(spec_path):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    rows = {}
    for runs in spec["groups"].values():
        for run in runs:
            f = Path(run) / "borderline_match2.csv"
            if not f.exists():
                continue
            with open(f, encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    k = (r["document"], r["meeting"], r["gold_id"], r["pred_owner"].lower(),
                         r["pred_action_object"].lower())
                    if k in rows:
                        rows[k]["runs"].append(Path(run).name)
                    else:
                        rows[k] = {**r, "runs": [Path(run).name]}
    items = list(rows.values())
    random.Random(0).shuffle(items)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "worksheet.csv", "w", newline="", encoding="utf-8-sig") as f:   # -sig: opens in Excel
        w = csv.DictWriter(f, fieldnames=SHOW)
        w.writeheader()
        for i, r in enumerate(items, 1):
            w.writerow({"row": i, **{c: r.get(c, "") for c in SHOW[1:-1]}, "same_commitment": ""})
    with open(OUT / "key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KEY)
        w.writeheader()
        for i, r in enumerate(items, 1):
            w.writerow({"row": i, "match2_score": r["match2_score"], "match2_pairs_it": r["match2_pairs_it"],
                        "evidence_matcher_pairs_it": r["evidence_matcher_pairs_it"], "runs": ";".join(r["runs"])})
    (OUT / "spec.json").write_text(json.dumps({"spec": spec_path, "n_rows": len(items)}, indent=2) + "\n",
                                   encoding="utf-8")
    print(f"Wrote {OUT / 'worksheet.csv'} ({len(items)} pairs) and {OUT / 'key.csv'}")


def agreement(pairs, col):
    """pairs: [(human_yes, row)] -> accuracy, precision and recall of the matcher's 'pairs it'."""
    tp = sum(1 for h, r in pairs if h and r[col] == "True")
    fp = sum(1 for h, r in pairs if not h and r[col] == "True")
    fn = sum(1 for h, r in pairs if h and r[col] != "True")
    acc = sum(1 for h, r in pairs if h == (r[col] == "True")) / len(pairs)
    p = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    return acc, p, rec, tp, fp, fn


def score():
    with open(OUT / "worksheet.csv", encoding="utf-8-sig") as f:
        sheet = {r["row"]: r for r in csv.DictReader(f)}
    with open(OUT / "key.csv", encoding="utf-8") as f:
        key = {r["row"]: r for r in csv.DictReader(f)}
    judged, skipped = [], 0
    for row, s in sheet.items():
        a = s["same_commitment"].strip().lower()
        if a in ("y", "yes", "1", "true"):
            judged.append((True, key[row]))
        elif a in ("n", "no", "0", "false"):
            judged.append((False, key[row]))
        else:
            skipped += 1
    if not judged:
        raise SystemExit("No answers yet: fill in same_commitment (y/n) in results/h5/worksheet.csv")
    f3 = lambda x: "–" if x is None else f"{x:.2f}"
    L = ["# H5: human check of match2 on borderline pairs", "",
         "Made by `python -m src.h5 score`. Pairs: system predictions vs. gold records whose match2 score is "
         "within 0.1 of the threshold, from the runs in `key.csv`; judged blind (no scores shown).", "",
         f"- Judged: {len(judged)} pairs ({skipped} left blank). The person said \"same commitment\" for "
         f"{sum(h for h, _ in judged)}.", "",
         "| Matcher | Agrees with the person | Precision of \"same\" | Recall of \"same\" | TP | FP | FN |",
         "|---|---|---|---|---|---|---|"]
    for name, col in (("match2", "match2_pairs_it"), ("match (evidence)", "evidence_matcher_pairs_it")):
        acc, p, r, tp, fp, fn = agreement(judged, col)
        L.append(f"| {name} | {acc:.2f} | {f3(p)} | {f3(r)} | {tp} | {fp} | {fn} |")
    L += ["", "## By match2 score", "", "| Score | Pairs | Person says same |", "|---|---|---|"]
    bins = [(0.5, 0.55), (0.55, 0.6), (0.6, 0.65), (0.65, 0.71)]
    for lo, hi in bins:
        xs = [h for h, r in judged if lo <= float(r["match2_score"]) < hi]
        if xs:
            L.append(f"| {lo:.2f}–{hi:.2f} | {len(xs)} | {sum(xs) / len(xs):.2f} |")
    L += ["", "Read: if the person says \"same\" well below 50% above the threshold (0.6) or well above 50% "
          "below it, match2's threshold is off on system output. Only borderline pairs are checked, so "
          "these rates are not the matcher's overall accuracy."]
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'report.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec")
    sub.add_parser("score")
    a = ap.parse_args()
    build(a.spec) if a.cmd == "build" else score()


if __name__ == "__main__":
    main()
