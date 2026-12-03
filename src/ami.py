"""Download and prepare AMI meetings from QMSum (Product domain).

    python -m src.ami                 # the default series (ES2006, ES2007, ES2010)
    python -m src.ami ES2008 IS1001   # other series; each gets meetings a-d

Writes, under data/ami/:
    raw/<meeting>.json             QMSum file as downloaded (never edited)
    transcripts_txt/<meeting>.txt  cleaned text, one turn per line: "Project Manager: ..."
    transcripts.json               {meeting: same text}, read by src.load
    series.json                    {series: [meetings in order]}

Cleaning (the only changes to the text): drop QMSum markers such as {vocalsound},
{disfmarker}, {gap}; remove the space before punctuation ("Okay . So ," -> "Okay. So,");
drop turns left with no words. Annotators and systems read exactly the same text.
"""
import argparse
import json
import re
import urllib.request
from pathlib import Path

QMSUM_URL = "https://raw.githubusercontent.com/Yale-LILY/QMSum/main/data/Product/all/{}.json"
DEFAULT_SERIES = ["ES2006", "ES2007", "ES2010"]
OUT = Path("data/ami")
AMI_ID = re.compile(r"^[A-Z]{2}\d{4}[a-d]$")  # e.g. ES2006a


def is_ami(uid):
    return bool(AMI_ID.match(uid))


def clean(text):
    text = re.sub(r"\{\w+\}", " ", text)               # {vocalsound} {disfmarker} {gap} ...
    text = re.sub(r"\s+([.,?!;:])", r"\1", text)        # "Okay . So ," -> "Okay. So,"
    text = re.sub(r"([.,?!;:])(?=[.,?!;:])\s*", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def to_text(turns):
    lines = []
    for t in turns:
        content = clean(t["content"])
        if re.search(r"\w", content):
            lines.append(f"{t['speaker']}: {content}")
    return "\n".join(lines) + "\n"


def fetch(meeting, raw_dir):
    path = raw_dir / f"{meeting}.json"
    if not path.exists():
        with urllib.request.urlopen(QMSUM_URL.format(meeting), timeout=60) as r:
            path.write_bytes(r.read())
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("series", nargs="*", default=DEFAULT_SERIES)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    out = Path(args.out)
    raw_dir, txt_dir = out / "raw", out / "transcripts_txt"
    raw_dir.mkdir(parents=True, exist_ok=True)
    txt_dir.mkdir(parents=True, exist_ok=True)
    cache_path, series_path = out / "transcripts.json", out / "series.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    series = json.loads(series_path.read_text(encoding="utf-8")) if series_path.exists() else {}

    for s in args.series:
        series[s] = [f"{s}{x}" for x in "abcd"]
        for m in series[s]:
            text = to_text(fetch(m, raw_dir)["meeting_transcripts"])
            cache[m] = text
            (txt_dir / f"{m}.txt").write_text(text, encoding="utf-8")
            speakers = sorted({line.split(":", 1)[0] for line in text.splitlines()})
            print(f"{m}: {text.count(chr(10))} turns, {len(text.split())} words, {', '.join(speakers)}")

    cache_path.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    series_path.write_text(json.dumps(series, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
