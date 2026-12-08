"""Structured incremental tracker (C10).

The transcript is read in order, a window of lines at a time; for an AMI series the state
carries over all four meetings. At each step the model sees the current records (latest version
of each), a few earlier lines for context and the NEW lines, and proposes operations:
create, revise, complete, cancel, mark_uncertain (prompt: src.prompt.TRACKER_PROMPTS, chosen by
config `tracker_prompt`, default TRACKER_VERSION).

The model only proposes. This module decides what is stored (following Heck et al. 2023) and
rejects, with a logged reason, any operation that:
    - is not a JSON object with a known "op", or whose record / changes fail the schema
    - has no evidence, has a span not found in the meeting transcript, or has no span in the
      NEW lines (grounding threshold from config)
    - targets an ID that does not exist or was cancelled
    - changes nothing (revise with no real change, complete when already completed, ...)
    - sets status "revised" itself (the program manages versions)
Accepted operations are written to SQLite as new rows and never overwrite: revise, complete and
cancel add a new version whose revision_of points to the previous one, as in the gold, where
the older version then reads "revised". mark_uncertain sets the uncertainty flag of the latest
version and is logged as an operation. The final state is exported in the gold format.

Run it with `python -m src.run --system tracker`. Window size: config `tracker_window_words`
(default 400) and `tracker_context_words` (default 120).
"""
import json
import logging
import re
import sqlite3

from .match import grounding_score, norm
from .parse import ParseError, extract_json_array
from .prompt import TRACKER_PROMPTS, TRACKER_RETRY, TRACKER_SYSTEM, TRACKER_VERSION
from .schema import Commitment

log = logging.getLogger(__name__)

FIELDS = ["owner", "action", "object", "commitment_force", "conditions_cnf", "deadline", "status", "uncertainty"]
OPS = {"create", "revise", "complete", "cancel", "mark_uncertain"}
SENT = re.compile(r"(?<=[.?!])\s+")

SCHEMA = """
CREATE TABLE records (doc TEXT, commitment_id TEXT, version INTEGER, uid TEXT, window INTEGER,
    owner TEXT, action TEXT, object TEXT, commitment_force TEXT, conditions_cnf TEXT, deadline TEXT,
    status TEXT, uncertainty INTEGER, revision_of TEXT, PRIMARY KEY (doc, commitment_id, version));
CREATE TABLE evidence (doc TEXT, commitment_id TEXT, version INTEGER, text TEXT);
CREATE TABLE operations (doc TEXT, window INTEGER, uid TEXT, idx INTEGER, op TEXT, target TEXT,
    accepted INTEGER, reason TEXT, payload TEXT);
"""


# ---------------------------------------------------------------- windows

def split_lines(text, max_words):
    """Transcript lines ("Speaker: words"); a line longer than max_words is cut at sentence ends."""
    out = []
    for line in (l.strip() for l in text.splitlines()):
        if not line:
            continue
        if len(line.split()) <= max_words:
            out.append(line)
            continue
        speaker, _, rest = line.partition(": ")
        prefix = f"{speaker}: " if rest and len(speaker) < 40 else ""
        chunk = []
        for s in SENT.split(rest if prefix else line):
            if chunk and len(" ".join(chunk + [s]).split()) > max_words:
                out.append(prefix + " ".join(chunk))
                chunk = []
            chunk.append(s)
        if chunk:
            out.append(prefix + " ".join(chunk))
    return out


def windows(text, size, context):
    """[(context_lines, new_lines)], new_lines up to `size` words, context = preceding lines up
    to `context` words (within the same meeting)."""
    lines = split_lines(text, size)
    out, cur, n = [], [], 0
    for line in lines:
        w = len(line.split())
        if cur and n + w > size:
            out.append(cur)
            cur, n = [], 0
        cur.append(line)
        n += w
    if cur:
        out.append(cur)
    res, prev = [], []
    for new in out:
        ctx, k = [], 0
        for line in reversed(prev):
            k += len(line.split())
            if k > context:
                break
            ctx.insert(0, line)
        res.append((ctx, new))
        prev = prev + new
    return res


# ---------------------------------------------------------------- state

class Store:
    """SQLite store of every version, its evidence and every proposed operation."""

    def __init__(self, path, doc):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        self.doc = doc
        self.next_id = 1

    def latest(self):
        rows = self.db.execute(
            "SELECT * FROM records r WHERE doc=? AND version=(SELECT MAX(version) FROM records "
            "WHERE doc=r.doc AND commitment_id=r.commitment_id) ORDER BY commitment_id", (self.doc,))
        cols = [c[0] for c in rows.description]
        return {r["commitment_id"]: r for r in (dict(zip(cols, x)) for x in rows.fetchall())}

    def add(self, rec, uid, window, evidence, revision_of=None, cid=None, version=1):
        if cid is None:
            cid, self.next_id = f"C{self.next_id:03d}", self.next_id + 1
        self.db.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (self.doc, cid, version, uid, window, rec.get("owner"), rec["action"], rec.get("object"),
                         rec["commitment_force"], json.dumps(rec.get("conditions_cnf") or []), rec.get("deadline"),
                         rec["status"], int(bool(rec.get("uncertainty"))), revision_of))
        self.db.executemany("INSERT INTO evidence VALUES (?,?,?,?)",
                            [(self.doc, cid, version, e) for e in evidence])
        return cid

    def log(self, window, uid, idx, op, accepted, reason=None, target=None):
        self.db.execute("INSERT INTO operations VALUES (?,?,?,?,?,?,?,?,?)",
                        (self.doc, window, uid, idx, op.get("op") if isinstance(op, dict) else None, target,
                         int(accepted), reason, json.dumps(op)[:4000]))

    def export(self):
        """All versions in the gold format; a version with a later version reads "revised"."""
        rows = self.db.execute("SELECT * FROM records WHERE doc=? ORDER BY commitment_id, version", (self.doc,))
        cols = [c[0] for c in rows.description]
        rows = [dict(zip(cols, x)) for x in rows.fetchall()]
        last = {}
        for r in rows:
            last[r["commitment_id"]] = max(last.get(r["commitment_id"], 0), r["version"])
        out = []
        for r in rows:
            ev = [x[0] for x in self.db.execute(
                "SELECT text FROM evidence WHERE doc=? AND commitment_id=? AND version=?",
                (self.doc, r["commitment_id"], r["version"]))]
            out.append({"uid": r["uid"], "commitment_id": r["commitment_id"], "version": r["version"],
                        "owner": r["owner"], "action": r["action"], "object": r["object"],
                        "commitment_force": r["commitment_force"], "conditions_cnf": json.loads(r["conditions_cnf"]),
                        "deadline": r["deadline"],
                        "status": "revised" if r["version"] < last[r["commitment_id"]] else r["status"],
                        "evidence": [{"source": "transcript", "text": e} for e in ev],
                        "revision_of": r["revision_of"], "uncertainty": bool(r["uncertainty"])})
        return out


# ---------------------------------------------------------------- validation

def evidence_spans(op):
    ev = op.get("evidence")
    if isinstance(ev, (str, dict)):
        ev = [ev]
    if not isinstance(ev, list):
        return []
    spans = [e.get("text") if isinstance(e, dict) else e for e in ev]
    return [s.strip() for s in spans if isinstance(s, str) and s.strip()]


def check_record(rec):
    """Validate a full record dict with the shared schema; returns the normalized dict or raises."""
    c = Commitment.model_validate({**rec, "commitment_id": "X", "evidence": [{"text": "x"}]})
    out = {k: getattr(c, k) for k in FIELDS}
    out["conditions_cnf"] = c.conditions_cnf
    return out


def apply_op(store, op, cur, uid, window, new_norm, meeting_norm, thr):
    """Validate and apply one operation. Returns (accepted, reason, target)."""
    if not isinstance(op, dict) or op.get("op") not in OPS:
        return False, "unknown operation", None
    kind = op["op"]
    spans = evidence_spans(op)
    if not spans:
        return False, "no evidence", op.get("id")
    if any(grounding_score(s, meeting_norm) < thr for s in spans):
        return False, "evidence not found in the transcript", op.get("id")
    if not any(grounding_score(s, new_norm) >= thr for s in spans):
        return False, "evidence not in the new lines", op.get("id")

    if kind == "create":
        rec = op.get("record")
        if not isinstance(rec, dict):
            return False, "create without a record", None
        try:
            rec = check_record({k: rec.get(k) for k in FIELDS if k in rec} | {"action": rec.get("action")})
        except Exception as e:
            return False, f"schema: {' '.join(str(e).split())[:150]}", None
        if rec["status"] == "revised":
            return False, "status 'revised' is set by the program", None
        cid = store.add(rec, uid, window, spans)
        return True, None, cid

    cid = str(op.get("id") or "").split("-v")[0].strip()
    if cid not in cur:
        return False, "unknown id", cid
    old = cur[cid]
    if old["status"] == "cancelled" and kind != "mark_uncertain":
        return False, "target was cancelled", cid
    base = {k: old[k] for k in FIELDS}
    base["conditions_cnf"] = json.loads(old["conditions_cnf"])
    base["uncertainty"] = bool(old["uncertainty"])

    if kind == "mark_uncertain":
        if base["uncertainty"]:
            return False, "already uncertain", cid
        store.db.execute("UPDATE records SET uncertainty=1 WHERE doc=? AND commitment_id=? AND version=?",
                         (store.doc, cid, old["version"]))
        return True, None, cid
    if kind == "complete":
        if base["status"] == "completed":
            return False, "already completed", cid
        new = base | {"status": "completed"}
    elif kind == "cancel":
        new = base | {"status": "cancelled"}
    else:   # revise
        ch = op.get("changes")
        if not isinstance(ch, dict) or not ch:
            return False, "revise without changes", cid
        bad = sorted(set(ch) - set(FIELDS))
        if bad:
            return False, f"cannot change {bad}", cid
        if ch.get("status") == "revised":
            ch = {k: v for k, v in ch.items() if k != "status"}
        new = base | ch
    try:
        new = check_record(new)
    except Exception as e:
        return False, f"schema: {' '.join(str(e).split())[:150]}", cid
    if all(norm(json.dumps(new[k])) == norm(json.dumps(base[k])) for k in FIELDS):
        return False, "no change", cid
    store.add(new, uid, window, spans, revision_of=f"{cid}-v{old['version']}", cid=cid, version=old["version"] + 1)
    return True, None, cid


# ---------------------------------------------------------------- running

def state_text(cur):
    if not cur:
        return "(none yet)"
    out = []
    for cid, r in cur.items():
        cond = " AND ".join(" OR ".join(g) for g in json.loads(r["conditions_cnf"])) or "none"
        out.append(f"{cid} v{r['version']} | meeting {r['uid']} | owner: {r['owner']} | action: {r['action']} | "
                   f"object: {r['object']} | force: {r['commitment_force']} | status: {r['status']} | "
                   f"deadline: {r['deadline']} | condition: {cond} | uncertain: {bool(r['uncertainty'])}")
    return "\n".join(out)


def window_messages(uid, k, n, cur, ctx, new, system=TRACKER_SYSTEM):
    user = (f"Meeting: {uid} (meeting {k} of {n})\n\nCurrent records:\n{state_text(cur)}\n\n"
            "Earlier lines (context only):\n" + ("\n".join(ctx) or "(start of meeting)") +
            "\n\nNEW lines:\n" + "\n".join(new) + "\n\nReturn the JSON array of operations for the NEW lines.")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def run_doc_tracker(doc, transcripts, tnorm, model, cfg, raw_dir):
    size = cfg.get("tracker_window_words", 400)
    context = cfg.get("tracker_context_words", 120)
    thr = cfg.get("grounding_threshold", 90)
    (raw_dir.parent / "tracker").mkdir(exist_ok=True)
    db_path = raw_dir.parent / "tracker" / f"{doc['name']}.sqlite"
    db_path.unlink(missing_ok=True)
    store = Store(db_path, doc["name"])
    raw_log = open(raw_dir / f"{doc['name']}.windows.jsonl", "w", encoding="utf-8")
    w_id, failed, stats = 0, 0, {}
    for k, uid in enumerate(doc["uids"], 1):
        for ctx, new in windows(transcripts[uid], size, context):
            w_id += 1
            cur = store.latest()
            messages = window_messages(uid, k, len(doc["uids"]), cur, ctx, new,
                                       TRACKER_PROMPTS[cfg.get("tracker_prompt", TRACKER_VERSION)])
            text = model(f"{doc['name']}#w{w_id}", messages)
            try:
                ops = extract_json_array(text)
                retried = False
            except ParseError:
                retried = True
                text2 = model(f"{doc['name']}#w{w_id}.retry", messages + [
                    {"role": "assistant", "content": text}, {"role": "user", "content": TRACKER_RETRY}])
                try:
                    ops = extract_json_array(text2)
                except ParseError:
                    ops, failed = None, failed + 1
                text = text + "\n--- retry ---\n" + text2
            raw_log.write(json.dumps({"window": w_id, "uid": uid, "new_words": sum(len(l.split()) for l in new),
                                      "retried": retried, "output": text}) + "\n")
            if ops is None:
                store.log(w_id, uid, -1, {"op": None}, False, "parse failed")
                continue
            new_norm = norm("\n".join(new))
            for i, op in enumerate(ops):
                cur = store.latest()
                ok, reason, target = apply_op(store, op, cur, uid, w_id, new_norm, tnorm[uid], thr)
                store.log(w_id, uid, i, op, ok, reason, target)
                key = (op.get("op") if isinstance(op, dict) else "?", "accepted" if ok else reason)
                stats[key] = stats.get(key, 0) + 1
            store.db.commit()
    raw_log.close()
    records = store.export()
    store.db.commit()
    store.db.close()
    info = [{"unit": doc["name"], "n_records": len(records), "windows": w_id, "window_words": size,
             "context_words": context, "parse_failed_windows": failed, "parse_failed": False, "invalid": [],
             "operations": [{"op": a, "result": b, "n": n} for (a, b), n in sorted(stats.items(), key=str)]}]
    return {**doc, "units": info, "records": records, "uid_reassigned": 0}
