"""Repeatable demo. Offline by default: no API key, no network, same output every time.

    python demo/demo.py            # parts 1-3, about 20 seconds
    python demo/demo.py --live     # also part 4: the real model on one short DEV meeting
                                   # (needs OPENROUTER_API_KEY in .env; costs well under $0.01)

1. Tracker walkthrough: the tracker code (src/tracker.py) on a short two-meeting conversation
   written for this demo. The model is replaced by a script that proposes fixed operations,
   some of them bad, so you can see what the code accepts, what it rejects and why, and the
   version history it stores in SQLite.
2. The whole pipeline for each system on one DEV meeting with the mock model (it echoes the
   gold plus one invented record): load, prompt, parse, place, score, write a run folder.
3. The TEST results, reproduced from the saved runs in runs/: every run is re-scored and
   compared with its reported numbers.
Output folders go to demo/output/ (git-ignored), replaced on every run.
"""
import argparse
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import os  # noqa: E402
os.chdir(ROOT)

import yaml  # noqa: E402

from src.match import norm  # noqa: E402
from src.tracker import run_doc_tracker  # noqa: E402

OUT = ROOT / "demo" / "output"
MOCK_DOC = "DenverCityCouncil_11302015_15-0868"   # DEV, 957 words, 6 gold records
LIVE_DOC = "DenverCityCouncil_07082019_19-0296"   # DEV, 290 words, 1 gold record

# ---------------------------------------------------------------- part 1

MEETINGS = {   # written for this demo
    "DEMOa": ["Project Manager: Okay, next steps, I'll send the minutes to everyone after the meeting.",
              "Industrial Designer: I can look into rubber buttons if the budget allows it.",
              "Marketing: We should maybe check what remote controls cost in the shops."],
    "DEMOb": ["Project Manager: About the minutes, I'll send them by Friday instead.",
              "Industrial Designer: The budget came through, so I'll do the rubber buttons by next meeting.",
              "Project Manager: And I sent the minutes this morning, so that one is done.",
              "Marketing: Forget the shop prices, we don't need them anymore."],
}

REC = lambda **kw: {"owner": None, "object": None, "deadline": None, "conditions_cnf": [], "uncertainty": False, **kw}
SCRIPT = {   # phrase in the NEW lines -> operations the "model" proposes
    "send the minutes to everyone": [
        {"op": "create", "record": REC(owner="Project Manager", action="send", object="the minutes",
                                       commitment_force="firm_commitment", status="active", deadline="after the meeting"),
         "evidence": ["I'll send the minutes to everyone after the meeting"]}],
    "rubber buttons if the budget": [
        {"op": "create", "record": REC(owner="Industrial Designer", action="look into", object="rubber buttons",
                                       commitment_force="conditional_promise", status="proposed",
                                       conditions_cnf=[["the budget allows it"]]),
         "evidence": ["I can look into rubber buttons if the budget allows it"]}],
    "check what remote controls cost": [
        {"op": "create", "record": REC(owner="Team", action="check", object="remote control prices in shops",
                                       commitment_force="suggestion", status="proposed"),
         "evidence": ["We should maybe check what remote controls cost in the shops"]},
        {"op": "create", "record": REC(owner="Marketing", action="cancel", object="the project",
                                       commitment_force="firm_commitment", status="active"),
         "evidence": ["we decided to cancel the whole project"]}],          # invented quote
    "by Friday instead": [
        {"op": "revise", "id": "C001", "changes": {"deadline": "by Friday"},
         "evidence": ["I'll send them by Friday instead"]},
        {"op": "revise", "id": "C001", "changes": {"owner": "Project Manager"},
         "evidence": ["I'll send them by Friday instead"]}],                 # changes nothing
    "budget came through": [
        {"op": "revise", "id": "C002", "changes": {"commitment_force": "firm_commitment", "status": "active",
                                                   "conditions_cnf": [], "deadline": "by next meeting"},
         "evidence": ["The budget came through, so I'll do the rubber buttons by next meeting"]},
        {"op": "complete", "id": "C007", "evidence": ["The budget came through"]}],   # no such record
    "sent the minutes this morning": [
        {"op": "complete", "id": "C001", "evidence": ["I sent the minutes this morning"]},
        {"op": "create", "record": REC(owner="Project Manager", action="send", object="the minutes",
                                       commitment_force="firm_commitment", status="active"),
         "evidence": ["I'll send them by Friday instead"]}],   # real quote, but from an earlier window
    "Forget the shop prices": [
        {"op": "cancel", "id": "C003", "evidence": ["Forget the shop prices, we don't need them anymore"]}],
}


class ScriptedModel:
    """Stands in for the LLM: returns the scripted operations for the phrases in the NEW lines.
    The first answer in meeting b is not JSON, to show the retry."""
    def __init__(self):
        self.calls, self.garbled = [], False

    def __call__(self, unit, messages):
        self.calls.append(unit)
        user = messages[1]["content"]          # the window (a retry appends two more messages)
        if "Meeting: DEMOb" in user and not self.garbled:
            self.garbled = True
            return "Sure! Here is what changed in this part of the meeting."
        new = user.split("NEW lines:\n", 1)[1]
        return json.dumps([o for phrase, ops in SCRIPT.items() if phrase in new for o in ops])


def part1():
    print("=" * 78 + "\n1. Tracker walkthrough (scripted model, real tracker code)\n" + "=" * 78)
    run = OUT / "tracker_walkthrough"
    (run / "raw").mkdir(parents=True)
    texts = {u: "\n".join(lines) for u, lines in MEETINGS.items()}
    doc = {"name": "DEMO", "corpus": "ami", "uids": list(MEETINGS)}
    cfg = {"tracker_window_words": 20, "tracker_context_words": 20, "grounding_threshold": 90}
    model = ScriptedModel()
    out = run_doc_tracker(doc, texts, {u: norm(t) for u, t in texts.items()}, model, cfg, run / "raw")
    db = sqlite3.connect(run / "tracker" / "DEMO.sqlite")
    print(f"{len(model.calls)} model calls ({sum(c.endswith('.retry') for c in model.calls)} retry after "
          "an answer that was not JSON). Operations, in order:\n")
    for window, uid, op, target, ok, reason, payload in db.execute(
            "SELECT window, uid, op, target, accepted, reason, payload FROM operations ORDER BY window, idx"):
        ev = (json.loads(payload).get("evidence") or [""])[0]
        verdict = "ACCEPTED" if ok else f"REJECTED: {reason}"
        print(f"  window {window} ({uid})  {op:<8} {target or '':<5} {verdict}\n      quote: \"{ev}\"")
    print("\nStored versions (nothing is overwritten; each change is a new version):\n")
    for r in out["records"]:
        extra = f", deadline: {r['deadline']}" if r["deadline"] else ""
        link = f"  <- revision of {r['revision_of']}" if r["revision_of"] else ""
        print(f"  {r['commitment_id']} v{r['version']} [{r['uid']}] {r['owner']}: {r['action']} {r['object']} "
              f"| {r['commitment_force']}, {r['status']}{extra}{link}")
    db.close()


# ---------------------------------------------------------------- part 2

def run_pipeline(system, doc, mock):
    cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
    cfg["runs_dir"] = str(OUT / "runs")
    conf = OUT / "config.yaml"
    conf.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    cmd = [sys.executable, "-m", "src.run", "--config", str(conf), "--system", system, "--docs", doc]
    out = subprocess.run(cmd + (["--mock"] if mock else []), capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"{system} failed:\n{out.stderr[-3000:]}")
    return out.stdout.strip().splitlines()


def part2():
    print("\n" + "=" * 78 + f"\n2. Whole pipeline, mock model, DEV meeting {MOCK_DOC}\n" + "=" * 78)
    print("The mock echoes the 6 gold records. For direct and summarize-then-extract it adds one invented\n"
          "record whose quote is not in the transcript: expect recall 1.00, precision 6/7, and that record\n"
          "counted as unsupported. The mock tracker proposes only the gold records (F1 1.00).\n")
    for system in ("direct", "summarize", "tracker"):
        lines = run_pipeline(system, MOCK_DOC, mock=True)
        print(f"[{system}]  " + "\n".join(l.replace(str(ROOT) + os.sep, "") for l in lines if l.strip()))
        print()


# ---------------------------------------------------------------- part 3

def part3():
    print("=" * 78 + "\n3. TEST results reproduced from the saved runs (re-scored now, offline)\n" + "=" * 78)
    from src.metrics import prf
    from src.test_analysis import load_texts, rescore
    spec = json.load(open("results/test/systems.json", encoding="utf-8"))
    _, texts = load_texts(spec)
    tnorm = {u: norm(t) for u, t in texts.items()}
    print(f"{'system':<24} {'run':<4} {'F1 match':>9} {'F1 match2':>10}   reported?")
    for system, runs in spec["groups"].items():
        f1s = []
        for k, run in enumerate(runs, 1):
            docs = rescore(run, tnorm)
            n_pred = sum(x["d"]["n_pred"] for x in docs)
            n_gold = sum(x["d"]["n_gold"] for x in docs)
            f = [prf(sum(len(x["d"][m]["pairs"]) for x in docs), n_pred, n_gold)[2] for m in ("match", "match2")]
            rep = json.load(open(f"{run}/metrics.json", encoding="utf-8"))
            same = abs(f[0] - rep["match"]["f1"]) < 1e-9 and abs(f[1] - rep["match2"]["f1"]) < 1e-9
            f1s.append(f)
            print(f"{system:<24} r{k:<3} {f[0]:>9.3f} {f[1]:>10.3f}   {'same as reported' if same else 'DIFFERENT'}")
        print(f"{system:<24} mean {sum(x[0] for x in f1s) / len(f1s):>9.3f} {sum(x[1] for x in f1s) / len(f1s):>10.3f}"
              "   (mean of the runs)")
    print("\nFull table with the paired bootstrap: python -m src.compare_runs results/test/systems.json")


# ---------------------------------------------------------------- part 4

def part4():
    print("\n" + "=" * 78 + f"\n4. Live: the real model (direct system) on DEV meeting {LIVE_DOC}\n" + "=" * 78)
    print("\n".join(run_pipeline("direct", LIVE_DOC, mock=False)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="also run the real model on one short meeting")
    args = ap.parse_args()
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    part1()
    part2()
    part3()
    if args.live:
        part4()


if __name__ == "__main__":
    main()
