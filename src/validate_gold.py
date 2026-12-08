"""Strict check of the adjudicated gold files before gold.json is built.

    python -m src.validate_gold          # exit code 1 if there is any error

Reads only; never changes a file. Checks every file named in config.yaml `splits`
(data/gold/adjudicated/meetingbank/<meeting_id>.json, data/gold/adjudicated/ami/<series>.json)
against the Annotation Guide format and the rules in data/gold/README.md.

Errors block the gold build (src.build_gold):
    - split config: a file in two splits, or listed both in a split and in `excluded`
    - missing file, or a file in adjudicated/ that is in no split and not excluded
    - invalid JSON, top level not a list, schema errors, missing or unknown keys, wrong types
    - uid not one of the file's meetings
    - "", "null", "none" or "n/a" written as a string where null is meant; empty owner or action
    - evidence: empty, contains a speaker label, copied from raw QMSum text ({disfmarker},
      "Yeah ."), or not found in the transcript
    - owner is a diarization label (Speaker N)
    - duplicate commitment_id + version in a file
    - revision_of: badly formed, target missing, different commitment_id, target in a later
      meeting, version 1 with revision_of, version > 1 without it
    - rule 5: a revised record whose status is not `revised`; status `revised` with no later
      version pointing to it
Warnings are worth a look but do not block:
    - revision_of skips a version; two records revise the same version
    - multi-role owner not alphabetical (rule 3); AMI owner that is not a role, Team or unknown;
      owner written as "we", "everyone", "team" (rule 3 says `Team`)
    - conditional_promise with no condition
    - a meeting with no records
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .match import grounding_score, norm
from .schema import Commitment, Force, Status

ADJUDICATED = Path("data/gold/adjudicated")
TRANSCRIPTS = {"meetingbank": Path("data/meetingbank/transcripts_txt"),
               "ami": Path("data/ami/transcripts_txt")}
SERIES = Path("data/ami/series.json")

GUIDE_KEYS = ["uid", "commitment_id", "version", "owner", "action", "object", "commitment_force",
              "conditions_cnf", "deadline", "status", "evidence", "revision_of", "uncertainty"]
OPTIONAL_KEYS = {"condition"}
NULLABLE_STR = ["owner", "object", "deadline", "revision_of", "condition"]
AMI_ROLES = ["Industrial Designer", "Marketing", "Project Manager", "User Interface"]
SPEAKER_LABEL = re.compile(r"Speaker \d+\s*:|\b(Project Manager|Marketing|User Interface|Industrial Designer)\s*:")
QMSUM_RAW = re.compile(r"\{\w+\}|\s[.,?!;:]")
EMPTYISH = {"", "null", "none", "n/a", "na"}
TEAM_WORDS = {"we", "us", "everyone", "everybody", "all", "group", "the group", "the team", "team"}


@dataclass
class GoldFile:
    stem: str            # meeting ID (MeetingBank) or series (AMI)
    corpus: str          # "meetingbank" or "ami"
    split: str           # "dev" or "test"
    path: Path
    uids: list           # meetings the file covers, in order
    records: list = field(default_factory=list)   # raw dicts in file order (valid files only)

    @property
    def rel(self):
        return f"{self.corpus}/{self.path.name}"


def gold_files(cfg, root=ADJUDICATED):
    """Every file named in cfg['splits'], in split order (dev, then test)."""
    series = json.loads(SERIES.read_text(encoding="utf-8"))
    files = []
    for split, stems in cfg["splits"].items():
        for stem in stems:
            if stem in series:
                files.append(GoldFile(stem, "ami", split, root / "ami" / f"{stem}.json", list(series[stem])))
            else:
                files.append(GoldFile(stem, "meetingbank", split, root / "meetingbank" / f"{stem}.json", [stem]))
    return files


def owner_parts(owner):
    """'A, B and C' / 'A, B, and C' -> ['A', 'B', 'C']."""
    parts = re.split(r",\s*(?:and\s+)?|\s+and\s+", owner)
    return [p.strip() for p in parts if p.strip()]


def revision_key(revision_of):
    """'C001-v2' -> ('C001', 2); None if badly formed."""
    m = re.fullmatch(r"(.+)-v(\d+)", revision_of or "")
    return (m.group(1), int(m.group(2))) if m else None


def check_record(raw, f, i, tnorm, thr, err, warn):
    """Field-level checks for one record. Returns True if the record is usable."""
    if not isinstance(raw, dict):
        err(f"{f.rel} #{i}: not a JSON object")
        return False
    tag = f"{f.rel} #{i} {raw.get('uid', '?')} {raw.get('commitment_id', '?')} v{raw.get('version', '?')}"
    ok = True
    missing = [k for k in GUIDE_KEYS if k not in raw]
    unknown = sorted(set(raw) - set(GUIDE_KEYS) - OPTIONAL_KEYS)
    if missing:
        err(f"{tag}: missing keys {missing}")
    if unknown:
        err(f"{tag}: unknown keys {unknown} (typo?)")
    try:
        Commitment.model_validate(raw)
    except Exception as e:
        err(f"{tag}: schema error: {' '.join(str(e).split())[:200]}")
        return False
    for k, allowed in (("commitment_force", [x.value for x in Force]), ("status", [x.value for x in Status])):
        if raw.get(k) not in allowed:
            err(f"{tag}: {k} {raw.get(k)!r} must be written exactly as one of {allowed}")
            ok = False
    if raw.get("uid") not in f.uids:
        err(f"{tag}: uid {raw.get('uid')!r} is not a meeting of this file ({', '.join(f.uids)})")
        ok = False
    if type(raw.get("version", 1)) is not int:
        err(f"{tag}: version must be an integer, got {raw.get('version')!r}")
        ok = False
    if type(raw.get("uncertainty", False)) is not bool:
        err(f"{tag}: uncertainty must be true or false, got {raw.get('uncertainty')!r}")
    if not isinstance(raw.get("commitment_id"), str) or not raw["commitment_id"].strip():
        err(f"{tag}: commitment_id must be a non-empty string")
        ok = False
    for k in NULLABLE_STR:
        v = raw.get(k)
        if v is not None and not isinstance(v, str):
            err(f"{tag}: {k} must be a string or null, got {v!r}")
        elif isinstance(v, str) and v.strip().lower() in EMPTYISH:
            err(f"{tag}: {k} is the string {v!r}; use null" + (" (or 'unknown')" if k == "owner" else ""))
    if not isinstance(raw.get("action"), str) or not raw["action"].strip():
        err(f"{tag}: action is empty")
    cnf = raw.get("conditions_cnf", [])
    if not (isinstance(cnf, list) and all(isinstance(g, list) and all(isinstance(x, str) for x in g) for g in cnf)):
        err(f"{tag}: conditions_cnf must be a list of lists of strings, got {cnf!r}")
    # Evidence: verbatim quotes from transcripts_txt, without labels or raw QMSum markup.
    ev = raw.get("evidence")
    if not isinstance(ev, list) or not ev:
        err(f"{tag}: evidence must be a non-empty list")
        ev = []
    uid = raw.get("uid")
    for j, e in enumerate(ev):
        text = e.get("text") if isinstance(e, dict) else None
        if not isinstance(text, str) or not text.strip():
            err(f"{tag}: evidence #{j} has no text")
            continue
        if SPEAKER_LABEL.search(text):
            err(f"{tag}: evidence #{j} contains a speaker label: {text[:70]!r}")
        if f.corpus == "ami" and QMSUM_RAW.search(text):
            err(f"{tag}: evidence #{j} copied from raw QMSum text; re-copy from "
                f"data/ami/transcripts_txt/: {text[:70]!r}")
        if uid in tnorm and grounding_score(text, tnorm[uid]) < thr:
            err(f"{tag}: evidence #{j} not found in the transcript of {uid}: {text[:70]!r}")
    # Owner (rule 3).
    owner = (raw.get("owner") or "").strip()
    if re.fullmatch(r"(?i)speaker\s*\d+", owner):
        err(f"{tag}: owner is a diarization label ({owner!r}); use the name or role")
    if owner.lower() in TEAM_WORDS and owner != "Team":
        warn(f"{tag}: owner {owner!r}; rule 3 writes a whole-group owner as 'Team'")
    parts = owner_parts(owner)
    if len(parts) > 1 and parts != sorted(parts, key=str.lower):
        warn(f"{tag}: owners not in alphabetical order ({owner!r}); rule 3")
    if f.corpus == "ami" and owner and not all(p in AMI_ROLES or p in ("Team", "unknown") for p in parts):
        warn(f"{tag}: AMI owner {owner!r} is not a role, 'Team' or 'unknown'")
    if raw.get("commitment_force") == "conditional_promise" and not cnf and not raw.get("condition"):
        warn(f"{tag}: conditional_promise with no condition")
    return ok


def check_links(f, records, err, warn):
    """IDs and revision chains within one file (AMI chains may cross meetings, never backwards)."""
    keys = Counter((r["commitment_id"], r["version"]) for r in records)
    for (cid, v), n in keys.items():
        if n > 1:
            err(f"{f.rel}: {cid} v{v} appears {n} times")
    by_key = {(r["commitment_id"], r["version"]): r for r in records}
    order = {u: j for j, u in enumerate(f.uids)}
    revised_by = defaultdict(list)
    for r in records:
        tag = f"{f.rel} {r['uid']} {r['commitment_id']} v{r['version']}"
        if not r.get("revision_of"):
            if r["version"] > 1:
                err(f"{tag}: version {r['version']} but no revision_of")
            continue
        if r["version"] == 1:
            err(f"{tag}: version 1 with revision_of {r['revision_of']!r}; a revision bumps the version")
        key = revision_key(r["revision_of"])
        if key is None:
            err(f"{tag}: revision_of {r['revision_of']!r} is not '<commitment_id>-v<version>'")
            continue
        t = by_key.get(key)
        if t is None:
            err(f"{tag}: revision_of {r['revision_of']!r} not found in this file")
            continue
        if key[0] != r["commitment_id"]:
            err(f"{tag}: revision_of {r['revision_of']!r} has a different commitment_id; rule 5 keeps the id")
        elif key[1] != r["version"] - 1:
            warn(f"{tag}: revision_of {r['revision_of']!r} skips a version")
        if order[t["uid"]] > order[r["uid"]]:
            err(f"{tag}: revision_of {r['revision_of']!r} is in a later meeting ({t['uid']})")
        revised_by[key].append(r)
    for key, rs in revised_by.items():
        t = by_key[key]
        if t["status"] != "revised":
            later = ", ".join("v%d" % x["version"] for x in rs)
            err(f"{f.rel} {t['uid']} {key[0]} v{key[1]}: revised by {later} but status is "
                f"{t['status']!r}; rule 5 says 'revised'")
        if len(rs) > 1:
            warn(f"{f.rel} {key[0]} v{key[1]}: revised by {len(rs)} records")
    for r in records:
        if r["status"] == "revised" and (r["commitment_id"], r["version"]) not in revised_by:
            err(f"{f.rel} {r['uid']} {r['commitment_id']} v{r['version']}: status 'revised' but no later version revises it")


def validate(cfg, root=ADJUDICATED):
    """Return (files, errors, warnings). files[i].records holds the raw records of valid files."""
    errors, warnings = [], []
    thr = cfg.get("grounding_threshold", 90)
    files = gold_files(cfg, root)

    stems = Counter(f.stem for f in files)
    for s, n in stems.items():
        if n > 1:
            errors.append(f"config: {s} is listed {n} times in splits")
    excluded = set(cfg.get("excluded") or [])
    for s in excluded & set(stems):
        errors.append(f"config: {s} is both in a split and in excluded")
    named = {f.path.resolve() for f in files}
    for p in sorted(root.rglob("*.json")):
        if p.resolve() not in named:
            where = "excluded in config.yaml, so not used" if p.stem in excluded else \
                    "in no split; add it to config.yaml splits or excluded"
            (warnings if p.stem in excluded else errors).append(f"{p.relative_to(root).as_posix()}: {where}")

    for f in files:
        if not f.path.exists():
            errors.append(f"{f.rel}: missing (expected at {f.path.as_posix()})")
            continue
        tnorm = {}
        for u in f.uids:
            t = TRANSCRIPTS[f.corpus] / f"{u}.txt"
            if t.exists():
                tnorm[u] = norm(t.read_text(encoding="utf-8"))
            else:
                errors.append(f"{f.rel}: transcript {t.as_posix()} not found")
        n_err = len(errors)
        try:
            data = json.loads(f.path.read_bytes().decode("utf-8-sig"))
        except Exception as e:
            errors.append(f"{f.rel}: invalid JSON ({e})")
            continue
        if not isinstance(data, list):
            errors.append(f"{f.rel}: top level must be a list ([] if the meeting has nothing)")
            continue
        usable = [r for i, r in enumerate(data)
                  if check_record(r, f, i, tnorm, thr, errors.append, warnings.append)]
        check_links(f, usable, errors.append, warnings.append)
        counts = Counter(r["uid"] for r in usable)
        for u in f.uids:
            if not counts[u]:
                warnings.append(f"{f.rel}: meeting {u} has no records")
        if len(errors) == n_err:
            f.records = data
    return files, errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--adjudicated", default=str(ADJUDICATED))
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    files, errors, warnings = validate(cfg, Path(args.adjudicated))

    print(f"Checked {len(files)} files in {args.adjudicated} "
          f"({sum(len(f.uids) for f in files)} meetings, {sum(len(f.records) for f in files)} records in valid files)")
    print(f"\nErrors ({len(errors)}){': none' if not errors else ''}")
    for e in errors:
        print(f"  - {e}")
    print(f"\nWarnings ({len(warnings)}){': none' if not warnings else ''}")
    for w in warnings:
        print(f"  - {w}")
    print("\nOK: ready to build gold.json" if not errors else "\nFix the errors in data/gold/adjudicated/ first.")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
