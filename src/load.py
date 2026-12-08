"""Load gold annotations and MeetingBank transcripts."""
import json
import logging
from collections import defaultdict
from pathlib import Path

from .ami import is_ami
from .schema import Commitment

log = logging.getLogger(__name__)


def _read_records(path):
    text = Path(path).read_text(encoding="utf-8").strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        # Fall back to JSON Lines (one record per line).
        return [json.loads(line) for line in text.splitlines() if line.strip()]


def load_gold(path):
    """Return {uid: [Commitment, ...]}."""
    by_uid = defaultdict(list)
    for i, raw in enumerate(_read_records(path)):
        rec = Commitment.model_validate(raw)
        if not rec.uid:
            raise ValueError(f"Gold record {i} has no uid")
        by_uid[rec.uid].append(rec)
    return dict(by_uid)


def documents(cfg, split):
    """[{'name', 'corpus', 'uids'}] for a split in cfg['splits'] ('all' = every split).

    A document is what a system reads in one go and what is scored as a unit: one MeetingBank
    meeting, or one AMI series (its four meetings in order, data/ami/series.json), so that
    revisions can cross meetings.
    """
    if split != "all" and split not in cfg["splits"]:
        raise KeyError(f"No split {split!r} in config; have {sorted(cfg['splits'])}")
    series = json.loads(Path(cfg.get("ami_series", "data/ami/series.json")).read_text(encoding="utf-8"))
    return [{"name": s, "corpus": "ami" if s in series else "meetingbank", "uids": list(series.get(s, [s]))}
            for k, v in cfg["splits"].items() if split in (k, "all") for s in v]


def split_uids(cfg, split):
    """Meeting IDs of a split ('all' = every split); AMI series expand to their meetings."""
    return [u for d in documents(cfg, split) for u in d["uids"]]


SPEAKER_DATASET = "lytang/MeetingBank-transcript"
SPEAKER_CSVS = ("train.csv", "val.csv", "test.csv")


def _fetch_speaker_labeled(missing, repo_id):
    """{uid: text} from the speaker-labeled MeetingBank CSVs ("Speaker 3: ..." turns).

    Reads the repo's CSV files with the stdlib csv module instead of `datasets`,
    because pyarrow crashes on CPUs without AVX2. Files are cached by
    huggingface_hub (~/.cache/huggingface), not in the repo.
    """
    import csv
    import sys

    from huggingface_hub import hf_hub_download

    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))  # some transcripts exceed the default limit
    found = {}
    for name in SPEAKER_CSVS:
        path = hf_hub_download(repo_id, name, repo_type="dataset")
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row["meeting_id"] in missing:
                    found[row["meeting_id"]] = row["source"]
        if len(found) == len(missing):
            break
    return found


def _fetch_plain(missing, repo_id):
    """{uid: text} from the original huuuyeah/meetingbank release (no speaker labels)."""
    from datasets import load_dataset  # optional dependency; see requirements.txt

    ds = load_dataset(repo_id)
    return {row["uid"]: row["transcript"] for split in ds for row in ds[split] if row["uid"] in missing}


def load_transcripts(uids, cfg):
    """Return {uid: transcript} for the requested uids.

    Uses a local JSON file ({uid: transcript}) if cfg['transcripts_path'] is
    set. Otherwise pulls from Hugging Face and caches the needed transcripts in
    cfg['transcript_cache']. cfg['hf_dataset'] picks the release: the
    speaker-labeled lytang/MeetingBank-transcript (default) or the original
    huuuyeah/meetingbank (plain text, used for runs before Dec 2026).
    """
    uids = set(uids)
    if cfg.get("transcripts_path"):
        data = json.loads(Path(cfg["transcripts_path"]).read_text(encoding="utf-8"))
        missing = uids - data.keys()
        if missing:
            raise KeyError(f"Transcripts missing for: {sorted(missing)}")
        return {u: data[u] for u in uids}

    # AMI meetings (e.g. ES2006a) come from the cache built by `python -m src.ami`.
    ami_uids = {u for u in uids if is_ami(u)}
    ami = {}
    if ami_uids:
        ami_path = Path(cfg.get("ami_cache", "data/ami/transcripts.json"))
        ami_all = json.loads(ami_path.read_text(encoding="utf-8")) if ami_path.exists() else {}
        missing_ami = ami_uids - ami_all.keys()
        if missing_ami:
            raise KeyError(f"AMI meetings not prepared: {sorted(missing_ami)}. Run `python -m src.ami`.")
        ami = {u: ami_all[u] for u in ami_uids}
        uids -= ami_uids
        if not uids:
            return ami

    repo_id = cfg.get("hf_dataset", SPEAKER_DATASET)
    cache_path = Path(cfg.get("transcript_cache", "data/meetingbank/transcripts.json"))
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    missing = uids - cache.keys()
    if missing:
        fetch = _fetch_speaker_labeled if repo_id == SPEAKER_DATASET else _fetch_plain
        log.info("Fetching %d transcripts from %s", len(missing), repo_id)
        cache.update(fetch(missing, repo_id))
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=1), encoding="utf-8")
        still_missing = uids - cache.keys()
        if still_missing:
            raise KeyError(f"uids not found in {repo_id}: {sorted(still_missing)}")
    return {**{u: cache[u] for u in uids}, **ami}
