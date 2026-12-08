"""Tabulate groups of runs (e.g. repeated runs of one setting) with mean and spread.

    python -m src.compare_runs results/dev_final/groups.json

The spec is JSON: {"title": ..., "out": "results/.../runs_table.md", "notes": [...],
"groups": {"label": ["runs/<run>", ...], ...}, "paired": [["label A", "label B"], ...]}.
Every run must already be scored (metrics.json, per_doc.json, from src.run or src.score).
Writes a markdown table with one row per run and one mean (min-max) row per group, plus a CSV
next to it; with "paired", also a paired bootstrap over meetings of each pair's F1 difference
under both matchers (C12). Nothing is called; deterministic.
"""
import argparse
import csv
import json
import statistics
from pathlib import Path

COLS = [  # (header, function of (metrics, usage)) -> number
    ("Pred", lambda m: m["n_pred"]),
    ("P", lambda m: m["match"]["precision"]),
    ("R", lambda m: m["match"]["recall"]),
    ("F1", lambda m: m["match"]["f1"]),
    ("P match2", lambda m: m["match2"]["precision"]),
    ("R match2", lambda m: m["match2"]["recall"]),
    ("F1 match2", lambda m: m["match2"]["f1"]),
    ("F1 MB", lambda m: m["match"]["by_corpus"].get("meetingbank", {}).get("f1")),
    ("F1 AMI", lambda m: m["match"]["by_corpus"].get("ami", {}).get("f1")),
    ("F1 MB match2", lambda m: m["match2"]["by_corpus"].get("meetingbank", {}).get("f1")),
    ("F1 AMI match2", lambda m: m["match2"]["by_corpus"].get("ami", {}).get("f1")),
    ("Link F1", lambda m: m["match"]["revisions"]["f1"]),
    ("Cross-meeting link R", lambda m: m["match"]["revisions"]["cross_meeting_recall"]),
    ("Owner acc", lambda m: m["match"]["fields"]["owner_relaxed_acc"]),
    ("Named owner acc", lambda m: m["match"]["fields"]["named_owner_acc"]),
    ("Owner acc MB", lambda m: m["match"]["by_corpus"].get("meetingbank", {}).get("fields", {}).get("owner_relaxed_acc")),
    ("Force acc", lambda m: m["match"]["fields"]["force_acc"]),
    ("Status acc", lambda m: m["match"]["fields"]["status_acc"]),
    ("Unsupported", lambda m: m.get("unsupported_rate")),
    ("Cost $", lambda m: m["cost"]["cost_usd"]),
    ("Seconds", lambda m: m["cost"].get("seconds")),
]
INT = {"Pred", "Seconds"}


def fmt(h, v):
    if v is None:
        return "–"
    if h in INT:
        return f"{v:.0f}"
    if h == "Cost $":
        return f"{v:.3f}"
    return f"{v:.3f}" if h.startswith(("P", "R", "F1")) else f"{v:.2f}"


def row_values(run):
    m = json.loads((Path(run) / "metrics.json").read_text(encoding="utf-8"))
    out = {}
    for h, f in COLS:
        try:
            out[h] = f(m)
        except (KeyError, TypeError):
            out[h] = None
    return out


def meeting_counts(runs, matcher):
    """{meeting: [n_pred, n_gold, n_matched]} summed over the runs (pooling repeated runs)."""
    out = {}
    for run in runs:
        for doc in json.loads((Path(run) / "per_doc.json").read_text(encoding="utf-8")):
            for m, c in doc[matcher]["per_meeting"].items():
                acc = out.setdefault(m, [0, 0, 0])
                acc[0] += c["n_pred"]
                acc[1] += c["n_gold"]
                acc[2] += c["n_matched"]
    return out


def f1_from(c):
    """c: array [..., 3] of summed (pred, gold, matched) -> micro F1."""
    import numpy as np
    p, g, m = c[..., 0], c[..., 1], c[..., 2]
    return np.where(p + g > 0, 2 * m / np.maximum(p + g, 1), 0.0)


def paired_bootstrap(runs_a, runs_b, matcher, n=10000, seed=0):
    """Paired bootstrap over meetings of F1(A) - F1(B). Repeated runs of a system are pooled per
    meeting (their counts are summed), so run-to-run noise is averaged out and the meeting is the
    resampling unit. Returns F1 A, F1 B, difference, 95% CI, two-sided p, number of meetings."""
    import numpy as np
    a, b = meeting_counts(runs_a, matcher), meeting_counts(runs_b, matcher)
    ms = sorted(set(a) & set(b))
    A = np.array([a[m] for m in ms], dtype=float)
    B = np.array([b[m] for m in ms], dtype=float)
    fa, fb = float(f1_from(A.sum(0))), float(f1_from(B.sum(0)))
    idx = np.random.default_rng(seed).integers(0, len(ms), size=(n, len(ms)))
    d = f1_from(A[idx].sum(1)) - f1_from(B[idx].sum(1))
    lo, hi = np.percentile(d, [2.5, 97.5])
    p = min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean()))
    return fa, fb, fa - fb, float(lo), float(hi), float(p), len(ms)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    spec = json.loads(Path(ap.parse_args().spec).read_text(encoding="utf-8"))
    heads = ["Group", "Run"] + [h for h, _ in COLS]
    lines = [f"# {spec['title']}", "",
             f"Made by `python -m src.compare_runs {ap.parse_args().spec}` from the scored run folders; do not "
             "edit by hand. Group rows: mean (min–max) over the runs.", "",
             "| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    csv_rows = []
    for label, runs in spec["groups"].items():
        vals = [row_values(r) for r in runs]
        for r, v in zip(runs, vals):
            lines.append("| " + " | ".join([label, f"`{Path(r).name}`"] + [fmt(h, v[h]) for h, _ in COLS]) + " |")
            csv_rows.append({"group": label, "run": Path(r).name, **v})
        if len(runs) > 1:
            cells = []
            for h, _ in COLS:
                xs = [v[h] for v in vals if v[h] is not None]
                if not xs:
                    cells.append("–")
                elif h == "Cost $":
                    cells.append(f"{statistics.mean(xs):.3f}")
                else:
                    cells.append(f"**{fmt(h, statistics.mean(xs))}** ({fmt(h, min(xs))}–{fmt(h, max(xs))})")
            lines.append("| " + " | ".join([f"**{label}**", f"mean of {len(runs)}"] + cells) + " |")
    lines += ["", "P / R / F1 use `match` (evidence + action/object); columns marked match2 use owner + action + "
              "object. Link and field columns use `match` pairs. Cross-meeting link R = share of gold revision "
              "links that cross meetings which the run recovers. Owner acc ignores case, punctuation and titles; "
              "named owner acc counts only pairs whose gold owner is a named person, role or body (not "
              "`unknown` or `Team`). Unsupported = predictions whose evidence is not found in the document."]
    if spec.get("paired"):
        lines += ["", "## Paired bootstrap over meetings (A − B)", "",
                  "| A | B | Matcher | F1 A | F1 B | A − B | 95% CI | p (two-sided) | Meetings |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for ga, gb in spec["paired"]:
            for matcher in ("match", "match2"):
                fa, fb, d, lo, hi, p, n = paired_bootstrap(spec["groups"][ga], spec["groups"][gb], matcher)
                lines.append(f"| {ga} | {gb} | `{matcher}` | {fa:.3f} | {fb:.3f} | **{d:+.3f}** | "
                             f"[{lo:+.3f}, {hi:+.3f}] | {p:.4f} | {n} |")
        lines += ["", "10,000 resamples of meetings, seed 0. Repeated runs of a system are pooled per meeting "
                  "(counts summed), so F1 here is the micro F1 over all its runs. p = twice the share of "
                  "resamples on the other side of zero."]
    if spec.get("notes"):
        lines += ["", "## Notes", ""] + [f"- {n}" for n in spec["notes"]]
    out = Path(spec["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(out.with_suffix(".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
        w.writeheader()
        w.writerows(csv_rows)
    print(f"Wrote {out} and {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
