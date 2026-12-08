"""Run the direct-prompting baseline on a split and score it.

    python -m src.run --mock                          # no API calls
    python -m src.run --preset luna-low               # DEV (default split), model preset from config.yaml
    python -m src.run --preset luna-low --docs ES2010 # only some documents
    python -m src.run --preset gpt-4o-mini --prompt direct_v2 --corpus meetingbank
    python -m src.run --preset luna-low --split test  # once, after the freeze

A document is one MeetingBank meeting or one AMI series (src.load.documents). With prompts
direct_v3 and later (final: direct_v7) the model reads a whole document at once (meetings under "=== Meeting <ID> ==="
headers), so it can link revisions across meetings. direct_v2 is the midterm prompt: it reads
one meeting at a time, as at the midterm.

Each prediction is put in the meeting where its evidence is found (the model's uid is kept if
its evidence is found there too); predictions are then scored per meeting (src.score).

Writes runs/<name>_<prompt>_<split>_<time>/:
    config.json        settings used, prompt version, git commit, OpenRouter prices at run time
    raw/               raw model responses, one file per call
    predictions.json   parsed records per document, parse failures, invalid records
    usage.json         every API call: tokens, reasoning tokens, cost (USD), seconds; credit
                       before and after
    + the scoring outputs of src.score (metrics.json, per_doc.json, details.json, ...)
"""
import argparse
import json
import logging
import re
import subprocess
import time
from pathlib import Path

import yaml

from .load import documents, load_gold, load_transcripts
from .match import grounding_score, norm
from .model import BudgetExceeded, get_model, openrouter_credit, openrouter_prices
from .parse import ParseError, parse_records
from .prompt import (PROMPT_VERSION, PROMPTS, RETRY_MESSAGE, SUMMARY_VERSION, TRACKER_PROMPTS, TRACKER_VERSION,
                     build_messages, build_summary_messages, format_document, prompt_fingerprint)
from .score import score_run, summary_lines
from .tracker import run_doc_tracker

log = logging.getLogger("run")

MODEL_KEYS = ("model", "temperature", "reasoning_effort", "max_tokens", "seed", "model_kwargs")
FROZEN_PATHS = ["src", "config.yaml", "data/gold"]   # what the run's results depend on


def git_state():
    """The commit the run starts from, and whether the code, config or gold had uncommitted
    changes. Lets src.freeze check that a TEST run used the frozen code."""
    try:
        git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout.strip()
        return {"git_commit": git("rev-parse", "HEAD"),
                "git_dirty": bool(git("status", "--porcelain", "--", *FROZEN_PATHS))}
    except (OSError, subprocess.CalledProcessError):
        return {"git_commit": None, "git_dirty": None}


def call_and_parse(model, unit, messages, raw_dir):
    text = model(unit, messages)
    (raw_dir / f"{unit}.txt").write_text(text, encoding="utf-8")
    try:
        return parse_records(text) + (False, False)
    except ParseError:
        log.warning("%s: parse failed, retrying once", unit)
    retry = messages + [{"role": "assistant", "content": text}, {"role": "user", "content": RETRY_MESSAGE}]
    text = model(f"{unit}.retry", retry)
    (raw_dir / f"{unit}.retry.txt").write_text(text, encoding="utf-8")
    try:
        return parse_records(text) + (False, True)
    except ParseError as e:
        log.error("%s: parse failed after retry: %s", unit, e)
        return [], [], True, True


def place(pred, uids, tnorm, thr):
    """Put a prediction in the meeting where its evidence is found. Returns True if the
    model's own uid was missing, invalid or contradicted by the evidence."""
    if len(uids) == 1:
        changed = pred.uid not in (None, uids[0])
        pred.uid = uids[0]
        return changed
    score = {u: min((grounding_score(e.text, tnorm[u]) for e in pred.evidence), default=0.0) for u in uids}
    if pred.uid in uids and score[pred.uid] >= thr:
        return False
    best = max(uids, key=lambda u: score[u])
    new = best if score[best] >= thr else (pred.uid if pred.uid in uids else uids[0])
    changed = new != pred.uid
    pred.uid = new
    return changed


def run_doc_summarize(doc, transcripts, tnorm, model, cfg, raw_dir):
    """Summarize-then-extract (C9): one free-form summary per meeting, then the extraction prompt
    on the summaries alone (one call per document, so revisions can still cross meetings).
    Evidence is quoted from the summaries, so most of it is not found in the transcript: the
    unsupported rate and the evidence matcher understate this system; match2 is the fair one."""
    summaries = []
    for u in doc["uids"]:
        s = model(f"{u}.summary", build_summary_messages(transcripts[u]))
        (raw_dir / f"{u}.summary.txt").write_text(s, encoding="utf-8")
        summaries.append((u, s))
    text = format_document(summaries)
    preds, invalid, failed, retried = call_and_parse(
        model, doc["name"], build_messages(text, cfg["prompt"], source="summary"), raw_dir)
    moved = sum(place(p, doc["uids"], tnorm, cfg.get("grounding_threshold", 90)) for p in preds)
    info = [{"unit": doc["name"], "n_records": len(preds), "invalid": invalid, "parse_failed": failed,
             "retried": retried, "summary_words": {u: len(s.split()) for u, s in summaries}}]
    return {**doc, "units": info, "records": [p.model_dump() for p in preds], "uid_reassigned": moved}


def run_doc(doc, transcripts, tnorm, model, cfg, raw_dir):
    if cfg.get("system", "direct") == "summarize":
        return run_doc_summarize(doc, transcripts, tnorm, model, cfg, raw_dir)
    if cfg.get("system") == "tracker":
        return run_doc_tracker(doc, transcripts, tnorm, model, cfg, raw_dir)
    version = cfg["prompt"]
    if version == "direct_v2":   # midterm prompt: one meeting at a time, plain transcript
        units = [(u, [u], transcripts[u]) for u in doc["uids"]]
    else:
        units = [(doc["name"], doc["uids"], format_document([(u, transcripts[u]) for u in doc["uids"]]))]
    records, info, moved = [], [], 0
    for unit, uids, text in units:
        preds, invalid, failed, retried = call_and_parse(model, unit, build_messages(text, version), raw_dir)
        for p in preds:
            moved += place(p, uids, tnorm, cfg.get("grounding_threshold", 90))
            if len(units) > 1:   # per-meeting IDs restart at C001; keep them apart within the series
                p.commitment_id = f"{unit}:{p.commitment_id}"
                if p.revision_of:
                    p.revision_of = f"{unit}:{p.revision_of}"
        records += preds
        info.append({"unit": unit, "n_records": len(preds), "invalid": invalid,
                     "parse_failed": failed, "retried": retried})
    return {**doc, "units": info, "records": [p.model_dump() for p in records], "uid_reassigned": moved}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--mock", action="store_true", help="use the mock model (no API calls)")
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"],
                    help="documents from config.yaml splits (default dev). Run test once, after the freeze")
    ap.add_argument("--system", default="direct", choices=["direct", "summarize", "tracker"],
                    help="direct prompting (default), summarize-then-extract, or the incremental tracker")
    ap.add_argument("--preset", help="model settings from config.yaml model_presets")
    ap.add_argument("--prompt", choices=sorted(PROMPTS), help=f"prompt version (default: config, else {PROMPT_VERSION})")
    ap.add_argument("--corpus", choices=["meetingbank", "ami"], help="only this corpus")
    ap.add_argument("--docs", nargs="+", help="only these documents (meeting IDs / AMI series)")
    ap.add_argument("--limit", type=int, help="only the first N documents")
    ap.add_argument("--max-cost", type=float, help="stop once this run has cost more than this (USD)")
    ap.add_argument("--name", help="run name (default: preset or model)")
    ap.add_argument("--tracker-prompt", choices=sorted(TRACKER_PROMPTS),
                    help=f"tracker prompt version (default: config, else {TRACKER_VERSION})")
    ap.add_argument("--window-words", type=int, help="tracker window size in words (default: config, else 400)")
    ap.add_argument("--context-words", type=int, help="tracker context in words (default: config, else 120)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.preset:
        preset = cfg["model_presets"][args.preset]
        cfg.update({k: None for k in MODEL_KEYS if k != "model_kwargs"} | {"model_kwargs": {}} | preset)
    cfg["mock"] = bool(args.mock)
    cfg["prompt"] = args.prompt or cfg.get("prompt") or PROMPT_VERSION
    cfg["system"] = args.system
    if args.system != "direct" and cfg["prompt"] == "direct_v2":
        ap.error("summarize-then-extract and the tracker use the final label definitions, not direct_v2")
    if args.system == "summarize":
        cfg["summary_prompt"] = SUMMARY_VERSION
    if args.system == "tracker":
        cfg["tracker_prompt"] = args.tracker_prompt or cfg.get("tracker_prompt") or TRACKER_VERSION
        cfg["tracker_window_words"] = args.window_words or cfg.get("tracker_window_words") or 400
        cfg["tracker_context_words"] = args.context_words or cfg.get("tracker_context_words") or 120
    cfg["split"] = args.split
    # Fingerprint of the exact prompt text used, so every number can be tied to a prompt.
    cfg["prompt_sha256"] = prompt_fingerprint(
        args.system, cfg["tracker_prompt"] if args.system == "tracker" else cfg["prompt"])
    if args.max_cost is not None:
        cfg["max_cost"] = args.max_cost
    cfg["name"] = args.name or ("mock" if args.mock else args.preset or re.sub(r"[^\w.-]", "_", cfg["model"]))

    docs = documents(cfg, args.split)
    if args.corpus:
        docs = [d for d in docs if d["corpus"] == args.corpus]
    if args.docs:
        docs = [d for d in docs if d["name"] in args.docs]
    docs = docs[: args.limit] if args.limit else docs
    uids = [u for d in docs for u in d["uids"]]
    gold = load_gold(cfg["gold_path"])
    transcripts = load_transcripts(uids, cfg)
    tnorm = {u: norm(t) for u, t in transcripts.items()}
    model = get_model(cfg, {u: gold.get(u, []) for u in uids})

    # Folder: <name>_<prompt>_<split>_<time>; summarize-then-extract adds "summarize_" (its prompt
    # is the extraction prompt), the tracker's prompt name already says "tracker".
    system = "summarize_" if args.system == "summarize" else ""
    if args.system == "tracker":
        cfg["prompt"] = cfg["tracker_prompt"]
    out_dir = Path(cfg.get("runs_dir", "runs")) / f"{cfg['name']}_{system}{cfg['prompt']}_{args.split}_{time.strftime('%Y%m%d_%H%M%S')}"
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True)
    openrouter = not args.mock and cfg["model"].startswith("openrouter/")
    cfg["prices"] = openrouter_prices(cfg["model"].removeprefix("openrouter/")) if openrouter else None
    cfg.update(git_state())
    (out_dir / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    usage = {"credit_before": openrouter_credit() if openrouter else None}

    results, stopped = [], None
    for doc in docs:
        log.info("running %s (%d meetings)", doc["name"], len(doc["uids"]))
        try:
            results.append(run_doc(doc, transcripts, tnorm, model, cfg, raw_dir))
        except BudgetExceeded as e:
            stopped = str(e)
            log.error("stopping: %s", e)
            break
    usage |= {"calls": model.calls, "credit_after": openrouter_credit() if openrouter else None,
              "stopped": stopped}
    (out_dir / "usage.json").write_text(json.dumps(usage, indent=2), encoding="utf-8")
    (out_dir / "predictions.json").write_text(json.dumps(
        {"prompt": cfg["prompt"], "complete": stopped is None, "documents": results}, indent=2), encoding="utf-8")
    if not results:
        print(f"Nothing to score ({stopped}). Run folder: {out_dir}")
        return
    metrics = score_run(out_dir)
    print(f"\nResults written to {out_dir}" + (f"  (INCOMPLETE: {stopped})" if stopped else ""))
    print("\n".join(summary_lines(metrics)))


if __name__ == "__main__":
    main()
