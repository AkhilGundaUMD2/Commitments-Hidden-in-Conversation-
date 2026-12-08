"""Freeze record: every setting the TEST runs must use, and a check that a run used them.

    python -m src.freeze write             # results/freeze/freeze.json + freeze.md, from config.yaml
    python -m src.freeze check runs/<run>  # exit 1 if the run differs from the freeze

Written once, after DEV tuning and before TEST. The frozen code is the commit that adds
results/freeze/freeze.json (`git log -1 -- results/freeze/freeze.json`). The record holds, per
system, the model settings, prompt versions and the fingerprint of the exact prompt text
(src.prompt.prompt_fingerprint, also written into every run's config.json), the scoring
thresholds and the sha256 of the gold file.

For a TEST run, check also uses the git commit src.run records in config.json: the run must
start from the freeze commit or a later one with the same src/, config.yaml and gold, with no
uncommitted changes to them, and freeze.json itself must be committed.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

from .prompt import SUMMARY_VERSION, TRACKER_VERSION, prompt_fingerprint

OUT = Path("results/freeze")
MODEL_KEYS = ("model", "reasoning_effort", "max_tokens", "seed", "temperature", "model_kwargs")
SCORE_KEYS = ("grounding_threshold", "match_threshold", "evidence_weight", "text_threshold",
              "match2_threshold", "match2_owner_weight")
TRACKER_KEYS = {"tracker_window_words": 400, "tracker_context_words": 120}   # run.py defaults


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expected(cfg):
    model = {k: cfg.get(k) for k in MODEL_KEYS}
    model["model_kwargs"] = model["model_kwargs"] or {}
    final = cfg["prompt"]
    systems = {
        "direct": {"prompt": final, "prompt_sha256": prompt_fingerprint("direct", final)},
        "summarize": {"prompt": final, "summary_prompt": SUMMARY_VERSION,
                      "prompt_sha256": prompt_fingerprint("summarize", final)},
        "tracker": {"prompt": TRACKER_VERSION, "tracker_prompt": TRACKER_VERSION,
                    "prompt_sha256": prompt_fingerprint("tracker", TRACKER_VERSION),
                    **{k: cfg.get(k, v) for k, v in TRACKER_KEYS.items()}},
    }
    return {"model": model, "systems": systems, "scoring": {k: cfg.get(k) for k in SCORE_KEYS},
            "gold_path": cfg["gold_path"], "gold_sha256": sha256(cfg["gold_path"]),
            "test_split": cfg["splits"]["test"]}


def write(config):
    cfg = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    rec = {"frozen_on": time.strftime("%Y-%m-%d %H:%M"), "config": config, **expected(cfg)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "freeze.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    m = rec["model"]
    L = ["# Freeze record (before TEST)", "",
         "Made by `python -m src.freeze write`. Every TEST run must match this; check one with "
         "`python -m src.freeze check runs/<run>`. The frozen code is the commit that adds `freeze.json`; "
         "for TEST runs the check also confirms, from the git commit each run records, that `src/`, "
         "`config.yaml` and the gold were the frozen ones.", "",
         f"- Frozen on: {rec['frozen_on']}",
         f"- Model: `{m['model']}`, reasoning effort `{m['reasoning_effort']}`, max_tokens {m['max_tokens']}, "
         f"seed {m['seed']}, temperature {m['temperature']}",
         f"- Gold: `{rec['gold_path']}`, sha256 `{rec['gold_sha256'][:16]}...`",
         f"- TEST: {', '.join(rec['test_split'])}", "",
         "| System | Prompt(s) | Prompt fingerprint | Other settings |", "|---|---|---|---|"]
    for name, s in rec["systems"].items():
        prompts = ", ".join(f"`{s[k]}`" for k in ("prompt", "summary_prompt") if k in s)
        other = ", ".join(f"{k} {s[k]}" for k in TRACKER_KEYS if k in s) or "–"
        L.append(f"| {name} | {prompts} | `{s['prompt_sha256']}` | {other} |")
    L += ["", "Scoring: " + ", ".join(f"{k} {v}" for k, v in rec["scoring"].items()) + "."]
    (OUT / "freeze.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'freeze.json'} and {OUT / 'freeze.md'}")


def git_problems(cfg, record=OUT / "freeze.json"):
    """Why a TEST run's code may differ from the frozen code ([] if it doesn't)."""
    from .run import FROZEN_PATHS
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True)
    if git("status", "--porcelain", "--", str(record)).stdout.strip():
        return ["freeze.json has uncommitted changes: commit the freeze first"]
    frozen = git("log", "-1", "--format=%H", "--", str(record)).stdout.strip()
    commit = cfg.get("git_commit")
    if not commit:
        return ["the run recorded no git commit"]
    bad = []
    if cfg.get("git_dirty"):
        bad.append("src/, config.yaml or the gold had uncommitted changes when the run started")
    if git("merge-base", "--is-ancestor", frozen, commit).returncode != 0:
        bad.append(f"run commit {commit[:8]} does not include the freeze commit {frozen[:8]}")
    elif git("diff", "--quiet", frozen, commit, "--", *FROZEN_PATHS).returncode != 0:
        bad.append(f"src/, config.yaml or the gold changed between the freeze ({frozen[:8]}) and the run ({commit[:8]})")
    return bad


def check(run):
    rec = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))
    cfg = json.loads((Path(run) / "config.json").read_text(encoding="utf-8"))
    system = cfg.get("system", "direct")
    want = {**rec["model"], **rec["systems"][system], **rec["scoring"]}
    bad = []
    for k, v in want.items():
        got = cfg.get(k)
        if k == "model_kwargs":
            got = got or {}
        if got != v:
            bad.append(f"{k}: run {got!r}, freeze {v!r}")
    if sha256(rec["gold_path"]) != rec["gold_sha256"]:
        bad.append("gold file changed since the freeze")
    if cfg.get("mock"):
        bad.append("mock run")
    if cfg.get("split") == "test":
        bad += git_problems(cfg)
    print(f"{run}: " + ("matches the freeze" if not bad else "DIFFERS from the freeze"))
    for b in bad:
        print("   " + b)
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("write")
    w.add_argument("--config", default="config.yaml")
    c = sub.add_parser("check")
    c.add_argument("runs", nargs="+")
    a = ap.parse_args()
    if a.cmd == "write":
        write(a.config)
    else:
        ok = [check(r) for r in a.runs]
        sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
