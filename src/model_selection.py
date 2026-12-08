"""Model choice and prompt ablation (C1) on DEV, with the direct-prompting baseline.

    python -m src.model_selection              # run every config below, then write the report
    python -m src.model_selection --report     # only rebuild the report from runs listed in runs.json

Answers two questions before the systems are built:
1. Which model? The baseline with the final prompt (direct_v3) on all of DEV, for each model
   preset in config.yaml. Picked on DEV F1 against cost.
2. Were the midterm's empty outputs the model's fault or the prompt's (professor's feedback)?
   Old vs new prompt (direct_v2 / direct_v3) x old vs new model, on the DEV MeetingBank meetings.

Spending: each run has its own cap (--max-cost of src.run) and the whole experiment stops before
a run if the measured spend so far is over BUDGET. Costs are OpenRouter's billed costs.

Writes results/model_selection/: report.md, runs.json (run folders used), table.csv.
"""
import argparse
import csv
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml

from .score import MATCHERS

BUDGET = 1.50   # USD for the whole experiment (approved Dec 8)
OUT = Path("results/model_selection")
FINAL = "direct_v5"

# (preset, prompt, corpus or None, per-run cap in USD). Cheap models first.
CONFIGS = [
    ("luna-low", FINAL, None, 0.15),
    ("gpt-4o-mini", FINAL, None, 0.10),
    ("luna-high", FINAL, None, 0.20),
    ("haiku-5.5", FINAL, None, 0.20),
    ("gpt-4o-mini", "direct_v2", "meetingbank", 0.05),
    ("luna-low", "direct_v2", "meetingbank", 0.05),
    ("terra-medium", FINAL, None, 0.40),
    ("sol-medium", FINAL, None, 0.80),
]
# Prompt development on DEV before the comparison (luna-low unless noted); shown in the report.
DEVELOPMENT = [
    ("direct_v3", "first draft: v2 + adjudication rules + multi-meeting documents"),
    ("direct_v4", "round 1: label unaccepted suggestions and group plans; a status change reported "
                  "later is a new version"),
    ("direct_v5", "round 2: Project Manager assignments are firm commitments; record each decision the "
                  "team says it will make"),
]


def spent(runs):
    total = 0.0
    for r in runs:
        u = Path(r["dir"]) / "usage.json"
        if u.exists():
            total += sum(c.get("cost") or 0 for c in json.loads(u.read_text(encoding="utf-8")).get("calls", []))
    return total


def run_all(args):
    OUT.mkdir(parents=True, exist_ok=True)
    runs_file = OUT / "runs.json"
    runs = json.loads(runs_file.read_text(encoding="utf-8")) if runs_file.exists() else []
    done = {(r["preset"], r["prompt"], r["corpus"]) for r in runs if r.get("complete")}
    for preset, prompt, corpus, cap in CONFIGS:
        if (preset, prompt, corpus) in done:
            print(f"skip {preset} {prompt} {corpus or 'all'}: already done")
            continue
        so_far = spent(runs)
        if so_far >= BUDGET:
            print(f"budget reached (${so_far:.3f} of ${BUDGET}); not running {preset} {prompt}")
            break
        cap = min(cap, BUDGET - so_far)
        cmd = [sys.executable, "-m", "src.run", "--preset", preset, "--prompt", prompt,
               "--split", "dev", "--max-cost", f"{cap:.4f}"]
        if corpus:
            cmd += ["--corpus", corpus]
        print(f"\n=== {preset} {prompt} {corpus or 'all DEV'} (cap ${cap:.2f}, spent so far ${so_far:.3f})", flush=True)
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = p.stdout + p.stderr
        m = re.search(r"Results written to (\S.*?)(\s+\(INCOMPLETE.*)?$", out, re.M)
        if p.returncode or not m:
            print(out[-3000:])
            print(f"run failed (exit {p.returncode}); stopping")
            break
        print("\n".join(l for l in out.splitlines() if l.startswith(("  match", "  pred", "Results", "WARNING"))))
        runs.append({"preset": preset, "prompt": prompt, "corpus": corpus, "dir": m.group(1).strip(),
                     "complete": m.group(2) is None, "finished": time.strftime("%Y-%m-%d %H:%M")})
        runs_file.write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")
    print(f"\nTotal spent: ${spent(runs):.4f}")
    return runs


# ---------------------------------------------------------------- report

def f3(x):
    return "–" if x is None else f"{x:.3f}"


def f2(x):
    return "–" if x is None else f"{x:.2f}"


def load_run(r):
    d = Path(r["dir"])
    m = json.loads((d / "metrics.json").read_text(encoding="utf-8"))
    cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))
    preds = json.loads((d / "predictions.json").read_text(encoding="utf-8"))
    empty = sum(1 for doc in preds["documents"] for u in doc["uids"]
                if not any(x["uid"] == u for x in doc["records"]))
    return {**r, "m": m, "cfg": cfg, "empty_meetings": empty,
            "meetings": sum(len(doc["uids"]) for doc in preds["documents"])}


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def write_report(runs, cfg):
    R = [load_run(r) for r in runs if r.get("role", "comparison") == "comparison"]
    D = [load_run(r) for r in runs if r.get("role") == "development"]
    main = [r for r in R if r["prompt"] == FINAL and not r["corpus"]]
    abl = [r for r in R if r["corpus"] == "meetingbank"]
    total = spent([r for r in runs if r.get("role", "comparison") == "comparison"])
    total_all = spent(runs)
    dev_words = 25798   # results/gold/report.md, DEV total (transcript words without speaker labels)
    test_words = 47003

    rows, csv_rows = [], []
    for r in main:
        m, c = r["m"], r["m"]["cost"]
        x, x2 = m["match"], m["match2"]
        mb, ami = x["by_corpus"].get("meetingbank", {}), x["by_corpus"].get("ami", {})
        rows.append([f"`{r['preset']}`", r["cfg"]["model"].removeprefix("openrouter/"),
                     r["cfg"].get("reasoning_effort") or "–",
                     f"${c['cost_usd']:.3f}", f"{c['prompt_tokens']:,} / {c['completion_tokens']:,} ({c['reasoning_tokens']:,})",
                     f"{c['seconds']:.0f}", f"{m['n_pred']}", f3(x["precision"]), f3(x["recall"]),
                     f"**{f3(x['f1'])}** {x['f1_ci95']}", f3(x2["f1"]), f3(mb.get("f1")), f3(ami.get("f1")),
                     f2(x["revisions"]["f1"]), f2(m["unsupported_rate"]),
                     ("INCOMPLETE" if not r.get("complete") else "")])
        csv_rows.append({"preset": r["preset"], "model": r["cfg"]["model"], "effort": r["cfg"].get("reasoning_effort"),
                         "prompt": r["prompt"], "cost_usd": c["cost_usd"], "prompt_tokens": c["prompt_tokens"],
                         "completion_tokens": c["completion_tokens"], "reasoning_tokens": c["reasoning_tokens"],
                         "seconds": c["seconds"], "n_pred": m["n_pred"], "n_gold": m["n_gold"],
                         **{f"{k}_{n}": m[n][k] for n in MATCHERS for k in ("precision", "recall", "f1")},
                         "f1_ci_low": (x["f1_ci95"] or [None])[0], "f1_ci_high": (x["f1_ci95"] or [None, None])[1],
                         "f1_meetingbank": mb.get("f1"), "f1_ami": ami.get("f1"),
                         **{k: x["fields"][k] for k in ("force_acc", "status_acc", "uncertainty_acc", "owner_relaxed_acc",
                                                        "named_owner_acc", "deadline_acc", "force_kappa", "status_kappa")},
                         "link_f1": x["revisions"]["f1"], "cross_meeting_link_recall": x["revisions"]["cross_meeting_recall"],
                         "unsupported_rate": m["unsupported_rate"], "parse_failures": m["parse_failures"],
                         "run_dir": r["dir"]})

    field_rows = []
    for r in main:
        F, rev = r["m"]["match"]["fields"], r["m"]["match"]["revisions"]
        field_rows.append([f"`{r['preset']}`", f2(F["force_acc"]), f2(F["force_kappa"]), f2(F["status_acc"]),
                           f2(F["status_kappa"]), f2(F["status_completed"]["f1"]), f2(F["status_revised"]["f1"]),
                           f2(F["uncertainty_acc"]), f2(F["owner_relaxed_acc"]),
                           f"{f2(F['named_owner_acc'])} (n={F['named_owner_pairs']})", f2(F["action_acc"]),
                           f2(F["object_acc"]), f2(F["deadline_acc"]),
                           f"{rev['correct']}/{rev['gold_links']}", f"{rev['correct_cross_meeting']}/{rev['gold_cross_meeting']}",
                           rev["pred_links"]])

    abl_rows = []
    for r in sorted(abl, key=lambda r: (r["preset"], r["prompt"])):
        x = r["m"]["match"]
        abl_rows.append([f"`{r['preset']}`", r["prompt"], r["m"]["n_pred"], r["m"]["n_gold"], r["empty_meetings"],
                         f3(x["precision"]), f3(x["recall"]), f3(x["f1"]), f3(r["m"]["match2"]["f1"])])
    for r in main:
        if any(a["preset"] == r["preset"] for a in abl):
            mb = r["m"]["match"]["by_corpus"]["meetingbank"]
            mb2 = r["m"]["match2"]["by_corpus"]["meetingbank"]
            pd = json.loads((Path(r["dir"]) / "predictions.json").read_text(encoding="utf-8"))
            empty = sum(1 for d in pd["documents"] if d["corpus"] == "meetingbank" and not d["records"])
            abl_rows.append([f"`{r['preset']}`", FINAL, mb["n_pred"], mb["n_gold"], empty,
                             f3(mb["precision"]), f3(mb["recall"]), f3(mb["f1"]), f3(mb2["f1"])])
    abl_rows.sort(key=lambda x: (x[0], x[1]))

    notes = dict(DEVELOPMENT)
    final_luna = [r for r in main if r["preset"] == "luna-low"]
    dev_rows = []
    for r in sorted(D, key=lambda r: (r["preset"] != "luna-low", r["prompt"])) + final_luna:
        m, x = r["m"], r["m"]["match"]
        mb, ami = x["by_corpus"].get("meetingbank", {}), x["by_corpus"].get("ami", {})
        dev_rows.append([f"`{r['preset']}`", r["prompt"], notes.get(r["prompt"], ""), m["n_pred"],
                         f3(x["precision"]), f3(x["recall"]), f"**{f3(x['f1'])}**", f3(mb.get("f1")),
                         f3(ami.get("f1")), f2(x["fields"]["force_acc"]), f2(x["fields"]["status_acc"]),
                         f2(x["revisions"]["f1"]), f"${m['cost']['cost_usd']:.3f}"])

    cost_rows = []
    for r in main:
        c = r["m"]["cost"]["cost_usd"]
        cost_rows.append([f"`{r['preset']}`", f"${c:.3f}", f"${c * test_words / dev_words:.3f}",
                          f"${1000 * c / dev_words:.5f}"])

    L = ["# Model choice and prompt ablation (C1)", "",
         "Made by `python -m src.model_selection`; do not edit by hand. Per-run outputs are in the run "
         "folders listed in `runs.json`; every number below can be recomputed with `python -m src.score <run>`.", "",
         "## Setup", "",
         "- **System:** direct-prompting baseline (`src/run.py`): one call per document. A document is one "
         "MeetingBank meeting or one whole AMI series (four meetings under `=== Meeting <ID> ===` headers), so "
         "revisions can cross meetings. Predictions are put in the meeting where their evidence is found.",
         "- **Data:** DEV split (`config.yaml`): 5 MeetingBank meetings + AMI series ES2010 = 6 documents, "
         "9 meetings, 87 gold records, 18 gold revision links (17 cross-meeting). TEST was not touched.",
         f"- **Prompts:** `{FINAL}` = the prompt frozen for this comparison, developed on DEV (section 0); the "
         "final prompt adds one owner convention found here (`results/paper_notes.md`). `direct_v2` = midterm "
         "prompt, unchanged, reading one meeting at a time. All versions are in `src/prompt.py`; each run's "
         "`config.json` records a fingerprint (`prompt_sha256`) of the exact text.",
         "- **Models:** OpenRouter presets in `config.yaml` (`model_presets`). Reasoning models get no temperature "
         "(they do not accept one); gpt-4o-mini runs at temperature 0. Seed 0 where supported. One run per "
         "setting, so small differences are noise.",
         f"- **Scoring:** `src/score.py`. `match` = evidence + action/object (threshold "
         f"{cfg.get('match_threshold')}); `match2` = owner + action + object, no evidence (threshold "
         f"{cfg.get('match2_threshold')}, owner weight {cfg.get('match2_owner_weight')}; calibrated on human data, "
         "`results/match2_calibration/`). 95% CIs: bootstrap over meetings (1000 resamples, seed 0).",
         f"- **Cost:** OpenRouter's billed cost per call (`usage.json` in each run). Comparison runs: "
         f"**${total:.3f}**; with prompt development: **${total_all:.3f}** (budget ${BUDGET:.2f}).", "",
         "## 0. Prompt development (DEV, before the comparison)", "",
         "The prompt was developed on DEV only, by reading the errors of cheap runs (mostly `luna-low`), in two "
         "rounds. Each round fixed a pattern seen across many records, not single cases. The prompt was then "
         "frozen for the comparison below. Because it was tuned with `luna-low`, the comparison may slightly "
         "favor that model.", "",
         table(["Preset", "Prompt", "Change", "Pred", "P", "R", "F1", "F1 MB", "F1 AMI", "Force acc",
                "Status acc", "Link F1", "Cost"], dev_rows), "",
         "Development runs whose scores differ from what was printed at run time were re-scored with the final "
         "scorer (`python -m src.score`), so all rows use the same metrics. A `luna-high` run with `direct_v3` "
         "was stopped part-way when the prompt problems were found; it is not used.", "",
         f"## 1. Model choice ({FINAL}, all DEV)", "",
         table(["Preset", "Model", "Effort", "Cost", "Tokens in / out (reasoning)", "Seconds", "Pred",
                "P", "R", "F1 [95% CI]", "F1 match2", "F1 MB", "F1 AMI", "Link F1", "Unsupported", ""], rows), "",
         "P / R / F1 use `match`. Gold: 87 records (38 MeetingBank, 49 AMI). Unsupported = predictions whose "
         "evidence is not found in the transcript.", "",
         "## 2. Fields on matched pairs (match)", "",
         table(["Preset", "Force acc", "Force κ", "Status acc", "Status κ", "Completed F1", "Revised F1",
                "Uncert. acc", "Owner acc", "Named-owner acc", "Action", "Object", "Deadline",
                "Links found", "Cross-meeting found", "Links predicted"], field_rows), "",
         "Owner acc ignores case, punctuation and titles. Named-owner acc counts only pairs whose gold owner is a "
         "named person, role or body (not `unknown` or `Team`). κ is Cohen's kappa between system and gold "
         "labels on matched pairs (human-human κ on the first pass: force 0.70, status 0.72).", "",
         "## 3. Prompt ablation: midterm vs. final prompt (DEV MeetingBank, 5 meetings, 38 gold records)", "",
         "Professor's question: were the midterm's empty (`[]`) outputs due to a weak model or to the prompt?", "",
         table(["Model", "Prompt", "Pred", "Gold", "Empty meetings", "P", "R", "F1", "F1 match2"], abl_rows), "",
         f"`{FINAL}` rows are the MeetingBank part of the section-1 runs. Empty meetings = meetings with no "
         "predicted records (2 of the 5 meetings have only 1 gold record).", "",
         "## 4. Cost of the baseline", "",
         table(["Preset", "One DEV pass", "One TEST pass (scaled by words)", "Per 1k transcript words"], cost_rows), "",
         f"DEV has {dev_words:,} transcript words and TEST {test_words:,} (`results/gold/report.md`). "
         "The tracker reads the transcript in windows and makes many calls, so it will cost several times the "
         "baseline; summarize-then-extract about twice.", "",
         "## Notes", "",
         "- One run per setting on a small DEV set (9 meetings), so the CIs are wide; treat differences of a few "
         "points as noise.",
         "- Runs with reasoning models are not exactly repeatable (no temperature), which the paper should say.",
         "- TEST stays untouched until the freeze."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    if csv_rows:
        with open(OUT / "table.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
            w.writeheader()
            w.writerows(csv_rows)
    print(f"Wrote {OUT / 'report.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--report", action="store_true", help="only rebuild the report")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.report:
        runs = json.loads((OUT / "runs.json").read_text(encoding="utf-8"))
    else:
        runs = run_all(args)
    write_report(runs, cfg)


if __name__ == "__main__":
    main()
