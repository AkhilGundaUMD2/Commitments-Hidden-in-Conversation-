"""Write speaker-labeled MeetingBank transcripts as readable text files, one turn per line.

    python -m src.export_transcripts DenverCityCouncil_06192017_17-0498 LongBeachCC_05172022_22-0515
    python -m src.export_transcripts --gold      # every evaluated meeting (gold file + config uids)

Files go to data/meetingbank/transcripts_txt/<uid>.txt. AMI meetings are written by
`python -m src.ami` instead and are skipped here.
"""
import argparse
import re
from pathlib import Path

import yaml

from .ami import is_ami
from .load import load_gold, load_transcripts


def to_turns(text):
    """Put each 'Speaker N:' turn on its own line."""
    return re.sub(r"\s*(Speaker \d+:)", r"\n\1", text).strip() + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("uids", nargs="*", help="MeetingBank meeting ids")
    ap.add_argument("--gold", action="store_true", help="also export every evaluated meeting (gold file + config uids)")
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--out", default="data/meetingbank/transcripts_txt")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    uids = set(args.uids)
    if args.gold:
        # Gold meetings plus config `uids` (evaluated meetings with no commitments).
        uids |= set(load_gold(cfg["gold_path"])) | set(cfg.get("uids") or [])
    uids = {u for u in uids if not is_ami(u)}  # AMI text files come from `python -m src.ami`
    if not uids:
        ap.error("give at least one MeetingBank uid, or --gold")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for uid, text in sorted(load_transcripts(uids, cfg).items()):
        (out / f"{uid}.txt").write_text(to_turns(text), encoding="utf-8")
        print(out / f"{uid}.txt")


if __name__ == "__main__":
    main()
