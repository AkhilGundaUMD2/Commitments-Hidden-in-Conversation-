"""Build data/gold/gold.json from the adjudicated files.

    python -m src.build_gold              # validate, then write gold.json and results/gold/
    python -m src.build_gold --dry-run    # validate and print the statistics; write nothing

1. Runs the strict validator (src.validate_gold). Any error stops the build; nothing is written.
2. First build only: renames the midterm gold.json, byte for byte, to gold_midterm.json, so
   midterm runs can still be reproduced (set gold_path: data/gold/gold_midterm.json).
3. Writes gold.json: every adjudicated record, unchanged, in one JSON list (DEV files, then TEST
   files; records in file order). Which meetings are DEV or TEST stays in config.yaml `splits`.
   gold.json is generated: never edit it by hand. Fix data/gold/adjudicated/ and rebuild.
   A rebuild refuses to overwrite a gold.json that differs from the last build (--force to
   override).
4. Writes results/gold/ for the paper: report.md (dataset statistics, label distributions,
   comparison with the first passes) and stats.json.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from .agreement import ANNOTATORS, FORCES, OWNER_CATS, STATUSES, load_file, owner_cat
from .load import load_gold
from .match import match, norm
from .schema import Commitment
from .validate_gold import ADJUDICATED, TRANSCRIPTS, revision_key, validate

LABEL_PREFIX = re.compile(r"(?m)^(Speaker \d+|Project Manager|Marketing|User Interface|Industrial Designer):")
SCOPES = [("dev", "meetingbank"), ("dev", "ami"), ("test", "meetingbank"), ("test", "ami"),
          ("dev", None), ("test", None), (None, "meetingbank"), (None, "ami"), (None, None)]


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def scope_name(split, corpus):
    s = {"dev": "DEV", "test": "TEST", None: "All"}[split]
    c = {"meetingbank": "MeetingBank", "ami": "AMI", None: "total"}[corpus]
    return f"{s} {c}" if (split or corpus) else "All"


def pct(n, d):
    return f"{n} ({100 * n / d:.0f}%)" if d else "0"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


# ---------------------------------------------------------------- statistics

def flatten(files):
    """[(file, raw record)] in build order, plus {uid: (file, words)} for every gold meeting."""
    recs, meetings = [], {}
    for f in files:
        for u in f.uids:
            text = (TRANSCRIPTS[f.corpus] / f"{u}.txt").read_text(encoding="utf-8")
            meetings[u] = (f, len(LABEL_PREFIX.sub("", text).split()))
        recs += [(f, r) for r in f.records]
    return recs, meetings


def dataset_stats(recs, meetings, split, corpus):
    keep = lambda f: (split is None or f.split == split) and (corpus is None or f.corpus == corpus)
    rs = [(f, r) for f, r in recs if keep(f)]
    ms = {u: w for u, (f, w) in meetings.items() if keep(f)}
    by_key = {(f.stem, r["commitment_id"], r["version"]): r for f, r in rs}
    revisions = [(f, r) for f, r in rs if r.get("revision_of")]
    cross = sum(by_key[(f.stem, *revision_key(r["revision_of"]))]["uid"] != r["uid"] for f, r in revisions)
    versions = Counter((f.stem, r["commitment_id"]) for f, r in rs)
    words = sum(ms.values())
    return {
        "files": len({f.stem for f, _ in rs} | {meetings[u][0].stem for u in ms}),
        "meetings": len(ms),
        "words": words,
        "records": len(rs),
        "commitments": len(versions),
        "records_per_1k_words": round(1000 * len(rs) / words, 2) if words else 0,
        "meetings_without_records": sorted(u for u in ms if not any(r["uid"] == u for _, r in rs)),
        "revisions": len(revisions),
        "cross_meeting_revisions": cross,
        "commitments_with_revisions": sum(v > 1 for v in versions.values()),
        "longest_chain": max(versions.values(), default=0),
        "force": {k: sum(r["commitment_force"] == k for _, r in rs) for k in FORCES},
        "status": {k: sum(r["status"] == k for _, r in rs) for k in STATUSES},
        "owner_category": dict(Counter(owner_cat(r.get("owner")) for _, r in rs)),
        "uncertainty_true": sum(bool(r.get("uncertainty")) for _, r in rs),
        "deadline_set": sum(bool(r.get("deadline")) for _, r in rs),
        "condition_set": sum(bool(r.get("conditions_cnf") or r.get("condition")) for _, r in rs),
        "evidence_spans_per_record": round(sum(len(r["evidence"]) for _, r in rs) / len(rs), 2) if rs else 0,
    }


def first_pass_comparison(files, cfg, annotations):
    """How the adjudicated gold relates to each annotator's first pass, on the gold meetings.

    Records are paired per meeting with the scoring matcher (src.match). Annotator evidence is
    cleaned first, as in src.agreement, so raw-QMSum quotes still pair.
    """
    thr, ev_w = cfg.get("match_threshold", 0.6), cfg.get("evidence_weight", 0.6)
    tnorm = {u: norm((TRANSCRIPTS[f.corpus] / f"{u}.txt").read_text(encoding="utf-8"))
             for f in files for u in f.uids}
    out = {}
    for corpus in ("meetingbank", "ami", None):
        fs = [f for f in files if corpus is None or f.corpus == corpus]
        res = {"gold": 0, "in_both": 0, "in_neither": 0}
        for a in ANNOTATORS:
            res[a] = {"records": 0, "matched": 0, "force_same": 0, "status_same": 0, "owner_same": 0}
        for f in fs:
            ann = {}
            for a, folder in ANNOTATORS.items():
                p = Path(annotations) / folder / f.corpus / f"{f.stem}.json"
                ann[a] = load_file(p, a, f.corpus, set(f.uids), tnorm, cfg, []) if p.exists() else []
            for u in f.uids:
                gold = [Commitment.model_validate(r) for r in f.records if r["uid"] == u]
                res["gold"] += len(gold)
                found = defaultdict(set)
                for a in ANNOTATORS:
                    mine = [x.c for x in ann[a] if x.c.uid == u]
                    res[a]["records"] += len(mine)
                    for pi, gi, _ in match(mine, gold, thr, ev_w):
                        res[a]["matched"] += 1
                        found[gi].add(a)
                        res[a]["force_same"] += mine[pi].commitment_force == gold[gi].commitment_force
                        res[a]["status_same"] += mine[pi].status == gold[gi].status
                        res[a]["owner_same"] += norm(mine[pi].owner) == norm(gold[gi].owner)
                res["in_both"] += sum(len(found[g]) == len(ANNOTATORS) for g in range(len(gold)))
                res["in_neither"] += sum(not found[g] for g in range(len(gold)))
        for a in ANNOTATORS:
            r = res[a]
            r["f1_vs_gold"] = round(2 * r["matched"] / (r["records"] + res["gold"]), 3) if r["records"] + res["gold"] else None
            for k in ("force_same", "status_same", "owner_same"):
                r[k] = round(r[k] / r["matched"], 3) if r["matched"] else None
        out[corpus or "overall"] = res
    return out


# ---------------------------------------------------------------- report

def write_report(path, prov, stats, comp, per_file):
    L = ["# Gold standard", "",
         "Made by `python -m src.build_gold` from `data/gold/adjudicated/`; do not edit by hand.", ""]
    L += ["## Provenance", "",
          f"- Commit: `{prov['git_head']}`" + (" (adjudicated files or config.yaml had uncommitted changes)"
                                              if prov["uncommitted"] else ""),
          f"- `gold.json`: {prov['records']} records, sha256 `{prov['gold_sha256'][:16]}…`",
          f"- Midterm gold kept as `gold_midterm.json` (sha256 `{(prov['midterm_sha256'] or '?')[:16]}…`)",
          f"- Splits from `config.yaml`; excluded: {', '.join(prov['excluded']) or 'none'}", ""]

    L += ["## 1. Dataset", "",
          "Words are transcript words without speaker labels. A record is one version of a "
          "commitment; a revision is a record with `revision_of` set.", ""]
    hdr = ["Scope", "Files", "Meetings", "Words", "Records", "Commitments", "Records / 1k words",
           "Revisions", "Cross-meeting", "Revised commitments", "Longest chain"]
    L.append(table(hdr, [[scope_name(s, c), x["files"], x["meetings"], f"{x['words']:,}", x["records"],
                          x["commitments"], x["records_per_1k_words"], x["revisions"],
                          x["cross_meeting_revisions"], x["commitments_with_revisions"], x["longest_chain"]]
                         for (s, c), x in ((k, stats[scope_name(*k)]) for k in SCOPES)]))
    empty = stats["All"]["meetings_without_records"]
    L += ["", f"Meetings with no records: {', '.join(empty) if empty else 'none'}.", ""]

    L += ["## 2. Labels", ""]
    cols = [scope_name(None, "meetingbank"), scope_name(None, "ami"), "All"]
    n = {c: stats[c]["records"] for c in cols}
    rows = [[f"force: {k}"] + [pct(stats[c]["force"][k], n[c]) for c in cols] for k in FORCES]
    rows += [[f"status: {k}"] + [pct(stats[c]["status"][k], n[c]) for c in cols] for k in STATUSES]
    rows += [[f"owner: {k}"] + [pct(stats[c]["owner_category"].get(k, 0), n[c]) for c in cols] for k in OWNER_CATS]
    rows += [[k.replace("_", " ")] + [pct(stats[c][k], n[c]) for c in cols]
             for k in ("uncertainty_true", "deadline_set", "condition_set")]
    rows += [["evidence spans / record"] + [stats[c]["evidence_spans_per_record"] for c in cols]]
    L += [table(["Label"] + ["MeetingBank", "AMI", "All"], rows), ""]
    L += ["Owner categories: `person_or_role` = a named person, role or body; `ami_role` = one or "
          "more AMI roles; `team` = `Team`; `unknown`.", ""]

    L += ["## 3. Gold vs. the first passes", "",
          "Each annotator's first pass (tag `first-pass`) is paired with the gold, meeting by meeting, "
          "using the scoring matcher. Only the gold meetings are counted. This is not an independent "
          "human ceiling: the gold was built from these passes.", ""]
    rows = []
    for scope, res in comp.items():
        for a, folder in ANNOTATORS.items():
            r = res[a]
            rows.append([scope.replace("meetingbank", "MeetingBank").replace("ami", "AMI").replace("overall", "All"),
                         folder, r["records"], res["gold"], r["matched"], r["f1_vs_gold"],
                         r["force_same"], r["status_same"], r["owner_same"]])
    L += [table(["Scope", "Annotator", "Records", "Gold", "Matched", "F1 vs gold",
                 "Same force", "Same status", "Same owner"], rows), ""]
    o = comp["overall"]
    L += [f"Gold records found in both first passes: {pct(o['in_both'], o['gold'])}; "
          f"in neither (added or rewritten during adjudication): {pct(o['in_neither'], o['gold'])}.", ""]

    L += ["## 4. Per file", ""]
    L.append(table(["Split", "Corpus", "File", "Meetings", "Words", "Records", "Revisions"],
                   [[x["split"].upper(), x["corpus"], f"`{x['file']}`", x["meetings"], f"{x['words']:,}",
                     x["records"], x["revisions"]] for x in per_file]))
    L += ["", "## Notes for the paper", "",
          "- Adjudication: \\* *to confirm with the annotators.* The first passes disagreed mostly "
          "because the rules did not cover enough cases. After comparing their annotations, the "
          "annotators agreed on more rules together (now in `data/gold/README.md`) and revised the "
          "labels to follow them.",
          f"- {', '.join(prov['excluded'])} was labeled by both annotators (it counts in "
          "`results/agreement/`) but was not adjudicated, so it is not in the gold." if prov["excluded"] else "",
          "- Agreement numbers are in `results/agreement/report.md` (first pass, 25 meetings)."]
    path.write_text("\n".join(x for x in L if x is not None) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--adjudicated", default=str(ADJUDICATED))
    ap.add_argument("--annotations", default="data/gold/annotations", help="first passes, for section 3")
    ap.add_argument("--gold", default=None, help="output path (default: config gold_path)")
    ap.add_argument("--results", default="results/gold")
    ap.add_argument("--dry-run", action="store_true", help="validate and print statistics; write nothing")
    ap.add_argument("--force", action="store_true", help="overwrite a gold.json that differs from the last build")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    cfg.setdefault("grounding_threshold", 90)
    files, errors, warnings = validate(cfg, Path(args.adjudicated))
    for w in warnings:
        print(f"warning: {w}")
    if errors:
        for e in errors:
            print(f"error: {e}")
        sys.exit(f"\n{len(errors)} errors; nothing written. Fix data/gold/adjudicated/ "
                 "(details: python -m src.validate_gold).")

    recs, meetings = flatten(files)
    stats = {scope_name(*k): dataset_stats(recs, meetings, *k) for k in SCOPES}
    per_file = [{"split": f.split, "corpus": f.corpus, "file": f.stem, "meetings": len(f.uids),
                 "words": sum(meetings[u][1] for u in f.uids), "records": len(f.records),
                 "revisions": sum(bool(r.get("revision_of")) for r in f.records)} for f in files]
    comp = first_pass_comparison(files, cfg, args.annotations)

    for k in ("DEV total", "TEST total", "All"):
        x = stats[k]
        print(f"{k:10s} {x['meetings']:2d} meetings  {x['records']:3d} records  "
              f"{x['revisions']:2d} revisions ({x['cross_meeting_revisions']} cross-meeting)")
    if args.dry_run:
        print("\nDry run: nothing written.")
        return

    gold = Path(args.gold or cfg["gold_path"])
    midterm = gold.with_name("gold_midterm.json")
    out = Path(args.results)
    last = out / "stats.json"
    if gold.exists() and midterm.exists() and not args.force:
        built = json.loads(last.read_text(encoding="utf-8"))["provenance"]["gold_sha256"] if last.exists() else None
        if sha256(gold) != built:
            sys.exit(f"{gold} differs from the last build ({last}). It may have been edited by hand; "
                     "gold.json is generated. Nothing written. Use --force to overwrite.")

    payload = [r for _, r in recs]
    if gold.exists() and not midterm.exists():
        gold.rename(midterm)                       # byte for byte; midterm runs point here
        print(f"Renamed the midterm gold to {midterm}")
    tmp = gold.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(gold)

    # The pipeline must read back exactly what was written.
    back = load_gold(gold)
    n_back = sum(len(v) for v in back.values())
    if n_back != len(payload):
        sys.exit(f"Read back {n_back} records from {gold}, wrote {len(payload)}")

    status = git("status", "--porcelain", "--", args.adjudicated, args.config)
    prov = {"git_head": git("rev-parse", "--short", "HEAD"), "uncommitted": bool(status),
            "records": len(payload), "gold_path": gold.as_posix(), "gold_sha256": sha256(gold),
            "midterm_sha256": sha256(midterm) if midterm.exists() else None,
            "excluded": list(cfg.get("excluded") or []),
            "splits": {s: list(v) for s, v in cfg["splits"].items()}}
    out.mkdir(parents=True, exist_ok=True)
    last.write_text(json.dumps({"provenance": prov, "dataset": stats, "per_file": per_file,
                                "first_pass_vs_gold": comp}, indent=2) + "\n", encoding="utf-8")
    write_report(out / "report.md", prov, stats, comp, per_file)
    print(f"\nWrote {gold} ({len(payload)} records), {out / 'report.md'}, {last}")


if __name__ == "__main__":
    main()
