"""Error analysis of the TEST runs (C13; offline, no API calls, run folders unchanged).

    python -m src.error_analysis       # results/test/errors.md + errors.json

Sorts each system's errors into the categories the midterm report named (missed records,
extra records, force, owner, status and revision errors) and uses the annotators' first passes
(data/gold/annotations/, tag first-pass; read only) to tell genuine ambiguity from extraction
failure:
  - a missed gold record is "agreed" if both annotators had it in their first pass, "one
    annotator" if only one did, "added in adjudication" if neither;
  - an extra prediction is a "duplicate" (it matches a gold record already taken by another
    prediction), "contested" (it matches a first-pass record that the adjudication dropped),
    a "near miss" (best score against any gold record in [0.4, threshold)), or "no counterpart".
First-pass records are paired with the scoring matcher, as in src.build_gold. Also: a
long-input check (recall per meeting of each AMI series, DEV and TEST) and examples drawn at
random (seed 0), not chosen by hand. Matcher: `match` (the main one); the missed and extra
tables are also given under `match2`, the fair matcher for summarize-then-extract.

Owner naming check: the gold names AMI owners by role ("User Interface"); the prompts say to use
a person's name when one is said. In ES2006 and ES2007 the participants say their names, so
some owner "errors" are the right person under the wrong convention. NAMES maps each name to
the role of the speaker who introduced themselves with it (the introduction line is found in
the transcript and printed in the report), and named-owner accuracy and the hypothesis-(i)
owner test are recomputed with names mapped to roles, as a sensitivity check.
"""
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from .agreement import ANNOTATORS, load_file
from .build_gold import LABEL_PREFIX
from .match import match, norm, pair_score
from .match2 import match2, pair_score2
from .metrics import owner_cat, owner_relaxed
from .score import MATCHERS, links_of
from .test_analysis import (CFG, GOLD, OUT, SYSTEMS, TEST_SPEC, check_reproduces, load_texts,
                            paired_records, rescore, table)

DEV_SPEC = Path("results/dev_final/systems.json")
ANN_DIR = Path("data/gold/annotations")
NEAR = 0.4
SHORT = {"direct": "direct", "tracker": "tracker", "summarize-then-extract": "summarize"}
# AMI participants' names -> the role label they spoke under when they said the name (TEST series;
# DEV's ES2010 has no introductions). Checked against the transcript in name_evidence().
NAMES = {"ES2006": {"Cat": "Marketing", "Maarika": "User Interface", "Gaurav": "Industrial Designer",
                    "Jen": "Project Manager"},
         "ES2007": {"Catherine": "Industrial Designer", "Gabriel": "User Interface"}}


def role_of(owner, uid):
    """The owner with AMI participants' names replaced by their roles ("Interface Designer
    Maarika" -> "User Interface"; "Catherine, Gabriel" -> "Industrial Designer, User Interface").
    Unchanged if it contains no known name."""
    names = NAMES.get(uid[:6], {})
    if not owner or not names:
        return owner
    parts, changed = [], False
    for part in re.split(r",| and ", owner):
        hit = [r for n, r in names.items() if re.search(rf"\b{n}\b", part)]
        if hit:
            parts.append(hit[0]); changed = True
        elif part.strip():
            parts.append(part.strip())
    return ", ".join(sorted(parts)) if changed else owner


def name_evidence(texts):
    """[(series, name, role, meeting, line)]: the line where the speaker labeled with the role
    says the name. Fails if a mapping has no such line."""
    out = []
    for series, names in NAMES.items():
        for n, role in names.items():
            line = next(((u, l) for u in sorted(texts) if u.startswith(series)
                         for l in texts[u].splitlines() if l.startswith(f"{role}:") and re.search(rf"\b{n}\b", l)), None)
            assert line, (series, n, role)
            out.append((series, n, role, line[0], line[1][:120]))
    return out


def gkey(g):
    return (g.uid, g.commitment_id, g.version)


def score_fn(matcher):
    if matcher == "match":
        return lambda p, g: pair_score(p, g, CFG.get("evidence_weight", 0.6)), CFG.get("match_threshold", 0.6)
    return lambda p, g: pair_score2(p, g, CFG.get("match2_owner_weight", 0.2)), CFG.get("match2_threshold", 0.6)


def run_match(matcher, preds, golds):
    if matcher == "match":
        return match(preds, golds, CFG.get("match_threshold", 0.6), CFG.get("evidence_weight", 0.6))
    return match2(preds, golds, CFG.get("match2_threshold", 0.6), CFG.get("match2_owner_weight", 0.2))


# ---------------------------------------------------------------- first passes

def first_passes(docs, tnorm):
    """found: {gold key: annotators whose first pass has it (under `match`)};
    dropped: {uid: [first-pass records matching no gold record]}."""
    found, dropped = defaultdict(set), defaultdict(list)
    for doc in docs:
        ann = {}
        for a, folder in ANNOTATORS.items():
            p = ANN_DIR / folder / doc["corpus"] / f"{doc['name']}.json"
            ann[a] = load_file(p, a, doc["corpus"], set(doc["uids"]), tnorm, CFG, []) if p.exists() else []
        for u in doc["uids"]:
            gold = GOLD.get(u, [])
            for a in ANNOTATORS:
                mine = [x.c for x in ann[a] if x.c.uid == u]
                pairs = run_match("match", mine, gold)
                for pi, gi, _ in pairs:
                    found[gkey(gold[gi])].add(a)
                taken = {pi for pi, _, _ in pairs}
                dropped[u] += [m for i, m in enumerate(mine) if i not in taken]
    return found, dropped


def agreement_label(found, g):
    n = len(found.get(gkey(g), ()))
    return "agreed (both annotators)" if n == 2 else "one annotator" if n == 1 else "added in adjudication"


# ---------------------------------------------------------------- per-run errors

def missed_and_extra(rs, matcher, found, dropped):
    """Missed gold records and extra predictions of one run, with their categories."""
    fn, best = score_fn(matcher)
    missed, extra = [], []
    for x in rs:
        pairs = x["d"][matcher]["pairs"]
        mp, mg = {i for i, _, _ in pairs}, {j for _, j, _ in pairs}
        for j, g in enumerate(x["golds"]):
            if j not in mg:
                missed.append(g)
        for i, p in enumerate(x["preds"]):
            if i in mp:
                continue
            cand = [(fn(p, g), j) for j, g in enumerate(x["golds"]) if g.uid == p.uid]
            top, tj = max(cand, default=(0.0, None))
            if top >= best:
                cat = "duplicate of a found record" if tj in mg else "lost in the one-to-one assignment"
            elif any(fn(p, h) >= best for h in dropped.get(p.uid, [])):
                cat = "contested (an annotator had it; adjudication dropped it)"
            elif top >= NEAR:
                cat = f"near miss (score {NEAR}–{best})"
            else:
                cat = "no counterpart"
            near = x["golds"][tj] if tj is not None else None
            hum = next((h for h in dropped.get(p.uid, []) if fn(p, h) >= best), None)
            extra.append((cat, p, near, hum))
    return missed, extra


def revision_errors(x):
    """Each gold link: found, or why not. Each predicted link that is wrong: why."""
    pairs = x["d"]["match"]["pairs"]
    p2g = {i: j for i, j, _ in pairs}
    g2p = {j: i for i, j, _ in pairs}
    pl, _ = links_of(x["preds"])
    gl, _ = links_of(x["golds"])
    pred_link = dict(pl)                      # new pred -> old pred
    gold_set = set(gl)
    out_g, out_p = [], []
    for j, s in gl:
        if j not in g2p:
            out_g.append(("new version missed", j, s))
        elif s not in g2p:
            out_g.append(("old version missed", j, s))
        else:
            i = g2p[j]
            if pred_link.get(i) == g2p[s]:
                out_g.append(("found", j, s))
            elif i in pred_link:
                out_g.append(("both found, linked to another record", j, s))
            else:
                out_g.append(("both found, not linked", j, s))
    for i, t in pl:
        if (p2g.get(i), p2g.get(t)) in gold_set:
            continue
        if i not in p2g or t not in p2g:
            out_p.append("an end matches no gold record")
        else:
            out_p.append("both ends match gold records the gold does not link")
    return out_g, out_p


# ---------------------------------------------------------------- formatting

def rec(r):
    ev = " / ".join(e.text for e in r.evidence) if r.evidence else ""
    ev = ev if len(ev) <= 200 else ev[:197] + "..."
    return (f"{r.owner} | {r.action} {r.object or ''} | {r.commitment_force} | {r.status}"
            + (f" | deadline: {r.deadline}" if r.deadline else "") + f" | \"{ev}\"")


def pct(n, d):
    return f"{n / d:.2f}" if d else "–"


def sample(items, k, rng):
    seen, uniq = set(), []
    for it in items:
        key = it[0]
        if key not in seen:
            seen.add(key)
            uniq.append(it)
    return rng.sample(uniq, min(k, len(uniq)))


# ---------------------------------------------------------------- main

def main():
    spec = json.loads(TEST_SPEC.read_text(encoding="utf-8"))
    uids, texts = load_texts(spec)
    tnorm = {u: norm(t) for u, t in texts.items()}
    docs = json.loads((Path(spec["groups"]["direct"][0]) / "predictions.json").read_text(encoding="utf-8"))["documents"]
    print("re-scoring TEST runs ...")
    R = {s: [rescore(r, tnorm) for r in spec["groups"][s]] for s in SYSTEMS}
    for s in SYSTEMS:
        for run, rs in zip(spec["groups"][s], R[s]):
            check_reproduces(run, rs)
    found, dropped = first_passes(docs, tnorm)
    gold_all = [g for u in uids for g in GOLD.get(u, [])]
    res = {}
    L = ["# TEST: error analysis", "",
         "Made by `python -m src.error_analysis` (offline; the 9 TEST runs re-scored in memory, run folders "
         "unchanged). Categories are the ones the midterm report named. The annotators' first passes (tag "
         "`first-pass`, read only) separate genuine ambiguity from extraction failure. Counts are per run "
         "(the 3 runs' total / 3) unless marked. Matcher: `match` unless marked. Examples are drawn at random "
         "(seed 0), not chosen by hand. Every run re-scored here reproduces the pair counts in its `metrics.json`.", ""]

    # ---- 1. how the gold relates to the first passes
    lab = Counter(agreement_label(found, g) for g in gold_all)
    n_drop = sum(len(v) for u, v in dropped.items() if u in uids)
    res["gold_agreement"] = dict(lab)
    L += ["## 1. TEST gold vs. the annotators' first passes", "",
          f"Of the {len(gold_all)} TEST gold records, {lab['agreed (both annotators)']} were in both annotators' "
          f"first passes, {lab['one annotator']} in one, {lab['added in adjudication']} in neither (written during "
          f"adjudication). {n_drop} first-pass records (both annotators together) match no gold record: the "
          "adjudication dropped or merged them.", ""]

    # ---- 2. missed records
    L += ["## 2. Missed gold records (false negatives)", "",
          "Miss rate = share of the gold records in that row that the system did not find, averaged over its "
          "3 runs. Rows by the record's agreement in the first passes, status, force, corpus and owner.", ""]
    res["missed"] = {}
    for matcher in MATCHERS:
        attrs = [
            ("first passes", lambda g: agreement_label(found, g)),
            ("status", lambda g: g.status),
            ("force", lambda g: g.commitment_force),
            ("corpus", lambda g: "AMI" if g.uid[:2] == "ES" else "MeetingBank"),
            ("owner", lambda g: owner_cat(g.owner)),
            ("version", lambda g: "later version (has revision_of)" if g.revision_of else "first version"),
        ]
        missed = {s: [missed_and_extra(rs, matcher, found, dropped)[0] for rs in R[s]] for s in SYSTEMS}
        rows = []
        for name, f in attrs:
            vals = sorted({f(g) for g in gold_all})
            for v in vals:
                n = sum(f(g) == v for g in gold_all)
                cells = []
                for s in SYSTEMS:
                    m = sum(sum(f(g) == v for g in run) for run in missed[s]) / len(missed[s])
                    cells.append(pct(m, n))
                    res["missed"].setdefault(matcher, {}).setdefault(f"{name}: {v}", {})[s] = m / n if n else None
                rows.append([name, v, n] + cells)
        tot = [f"{sum(len(r) for r in missed[s]) / len(missed[s]):.0f}" for s in SYSTEMS]
        rows.append(["**all**", "", len(gold_all)] + [f"{pct(float(t), len(gold_all))} ({t} missed)" for t in tot])
        L += [f"**Under `{matcher}`**", ""] + table(["By", "Value", "Gold records"] + [f"{SHORT[s]} miss rate" for s in SYSTEMS], rows) + [""]

    # ---- 3. extra records
    L += ["## 3. Extra predictions (false positives)", "",
          "Per run: number of predictions that match no gold record, and what they are.", ""]
    res["extra"] = {}
    extras = {}
    for matcher in MATCHERS:
        ex = {s: [missed_and_extra(rs, matcher, found, dropped)[1] for rs in R[s]] for s in SYSTEMS}
        if matcher == "match":
            extras = ex
        cats = sorted({c for s in SYSTEMS for run in ex[s] for c, *_ in run})
        rows = []
        for c in cats:
            cells = []
            for s in SYSTEMS:
                n = sum(sum(x[0] == c for x in run) for run in ex[s]) / len(ex[s])
                tot = sum(len(run) for run in ex[s]) / len(ex[s])
                cells.append(f"{n:.1f} ({pct(n, tot)})")
                res["extra"].setdefault(matcher, {}).setdefault(c, {})[s] = n
            rows.append([c] + cells)
        rows.append(["**all extra predictions**"] + [f"{sum(len(r) for r in ex[s]) / len(ex[s]):.1f}" for s in SYSTEMS])
        by_force = []
        for fo in ("suggestion", "intention", "conditional_promise", "firm_commitment"):
            by_force.append([f"of which predicted {fo}"] + [
                f"{sum(sum(x[1].commitment_force == fo for x in run) for run in ex[s]) / len(ex[s]):.1f}" for s in SYSTEMS])
        L += [f"**Under `{matcher}`**", ""] + table(["Kind of extra prediction"] + [SHORT[s] for s in SYSTEMS], rows + by_force) + [""]

    # ---- 4. field errors on matched pairs
    L += ["## 4. Errors on matched pairs", "",
          "Counts summed over the 3 runs (`match` pairs). Force errors: see the confusion matrix in "
          "`analysis.md` §3.", ""]
    res["owner_errors"], res["status_confusion"] = {}, {}
    rows_o, rows_s = [], []
    for s in SYSTEMS:
        oc, sc = Counter(), Counter()
        for rs in R[s]:
            for x in rs:
                for (i, j, _), f in zip(x["d"]["match"]["pairs"], x["d"]["match"]["fields"]):
                    p, g = x["preds"][i], x["golds"][j]
                    if not f["owner_relaxed"]:
                        gc, pc = owner_cat(g.owner), owner_cat(p.owner)
                        named = ("person_or_role", "ami_role")
                        kind = ("AMI participant's name instead of the role" if role_of(p.owner, p.uid) != p.owner
                                else "wrong named owner" if gc in named and pc in named else
                                f"gold {gc}, predicted {pc}")
                        oc[kind] += 1
                    if not f["status"]:
                        sc[f"{g.status} → {p.status}"] += 1
        res["owner_errors"][s], res["status_confusion"][s] = dict(oc), dict(sc)
        rows_o += [[SHORT[s], k, n] for k, n in oc.most_common(6)]
        rows_s += [[SHORT[s], k, n] for k, n in sc.most_common(5)]
    L += ["**Owner errors** (most common kinds; categories: named person or role, AMI role, team, unknown)", ""]
    L += table(["System", "Kind (gold → predicted)", "Pairs, 3 runs"], rows_o) + [""]
    L += ["**Status errors** (most common, gold → predicted)", ""] + table(["System", "Gold → predicted", "Pairs, 3 runs"], rows_s) + [""]

    # ---- 5. owner naming convention
    L += ["## 5. Owner errors that are a naming convention (sensitivity check)", "",
          "The gold names AMI owners by role (`data/gold/README.md`). The prompts say to use a person's name "
          "when one is said and the role when there is none. In ES2006 and ES2007 the participants say their "
          "names, so systems sometimes write the name (\"Maarika\", \"Interface Designer Maarika\") where the "
          "gold has the role (\"User Interface\"): the right person under the other convention. Each name is "
          "mapped to the role label of the speaker who says it in the transcript:", ""]
    L += table(["Series", "Name", "Role", "Meeting", "Line"], [list(r) for r in name_evidence(texts)]) + [""]
    res["owner_naming"] = {"acc": {}, "tests": {}}
    rows = []
    for matcher in MATCHERS:
        for s in SYSTEMS:
            acc = {False: [], True: []}
            for rs in R[s]:
                ok = {False: [], True: []}
                for x in rs:
                    for (i, j, _), f in zip(x["d"][matcher]["pairs"], x["d"][matcher]["fields"]):
                        if f["gold_owner_named"]:
                            p, g = x["preds"][i], x["golds"][j]
                            ok[False].append(f["owner_relaxed"])
                            ok[True].append(owner_relaxed(role_of(p.owner, p.uid), g.owner))
                for k in ok:
                    acc[k].append(sum(ok[k]) / len(ok[k]))
            a0, a1 = (sum(acc[k]) / len(acc[k]) for k in (False, True))
            res["owner_naming"]["acc"].setdefault(matcher, {})[s] = {"frozen": a0, "names_mapped": a1}
            rows.append([f"`{matcher}`", SHORT[s], f"{a0:.2f}", f"{a1:.2f}"])
    L += ["**Named-owner accuracy** (mean of 3 runs), frozen scoring vs. names mapped to roles:", ""]
    L += table(["Matcher", "System", "Frozen scoring", "Names mapped to roles"], rows) + [""]

    def owner_per_gold(runs_rs, matcher, mapped):
        acc = defaultdict(list)
        for rs in runs_rs:
            for x in rs:
                for (i, j, _), f in zip(x["d"][matcher]["pairs"], x["d"][matcher]["fields"]):
                    if f["gold_owner_named"]:
                        p, g = x["preds"][i], x["golds"][j]
                        ok = owner_relaxed(role_of(p.owner, p.uid), g.owner) if mapped else f["owner_relaxed"]
                        acc[gkey(g)].append(float(ok))
        return {k: sum(v) / len(v) for k, v in acc.items()}

    rows = []
    for a, b in (("tracker", "direct"), ("tracker", "summarize-then-extract")):
        for mapped in (False, True):
            cells, oks = [], []
            for matcher in MATCHERS:
                r = paired_records(owner_per_gold(R[a], matcher, mapped), owner_per_gold(R[b], matcher, mapped))
                res["owner_naming"]["tests"][f"{a} - {b}, {'names mapped' if mapped else 'frozen'}, {matcher}"] = r
                cells.append(f"{r['a']:.2f} vs {r['b']:.2f}, {r['diff']:+.3f} [{r['lo']:+.3f}, {r['hi']:+.3f}] (n={r['n']})")
                oks.append((r["lo"] > 0 or r["hi"] < 0, r["diff"]))
            verdict = (f"{a if oks[0][1] > 0 else b} better" if all(o for o, _ in oks)
                       and len({d > 0 for _, d in oks}) == 1 else "no difference detected")
            verdict = f"post hoc: {verdict}" if mapped else verdict
            rows.append([f"{a} − {b}", "names mapped to roles" if mapped else "frozen scoring", *cells, verdict])
    L += ["**Hypothesis-(i) named-owner test, redone** (same method as `analysis.md` §7: gold records both "
          "systems matched, bootstrap over meetings; the frozen rows reproduce it). The mapped rows are a check "
          "made after TEST: they show how much of the frozen result is the naming convention, and are not "
          "counted as test results.", ""]
    L += table(["Difference", "Owner scoring", "`match`", "`match2`", "Verdict"], rows) + [""]

    # ---- 6. revision errors
    L += ["## 6. Revision-link errors", "",
          "Each gold revision link (old version → new version), per run: found, or why not. Then the "
          "system's wrong links. `match` pairs.", ""]
    res["revision"] = {}
    rows = []
    gcats = ["found", "new version missed", "old version missed", "both found, not linked",
             "both found, linked to another record"]
    pcats = ["an end matches no gold record", "both ends match gold records the gold does not link"]
    link_examples = []
    agg = {s: (Counter(), Counter()) for s in SYSTEMS}
    for s in SYSTEMS:
        for rs in R[s]:
            for x in rs:
                g, p = revision_errors(x)
                agg[s][0].update(c for c, *_ in g)
                agg[s][1].update(p)
                if s != "summarize-then-extract":
                    for c, j, t in g:
                        if c == "both found, not linked":
                            link_examples.append((f"{x['golds'][j].commitment_id}", s, x, j, t))
    n_runs = {s: len(R[s]) for s in SYSTEMS}
    for c in gcats:
        rows.append([f"gold link: {c}"] + [f"{agg[s][0][c] / n_runs[s]:.1f}" for s in SYSTEMS])
    for c in pcats:
        rows.append([f"wrong predicted link: {c}"] + [f"{agg[s][1][c] / n_runs[s]:.1f}" for s in SYSTEMS])
    res["revision"] = {s: {"gold_links": dict(agg[s][0]), "wrong_pred_links": dict(agg[s][1])} for s in SYSTEMS}
    L += table(["Per run"] + [SHORT[s] for s in SYSTEMS], rows) + [""]

    # ---- 7. long input
    L += ["## 7. Long input", "",
          "Direct reads a whole document (a MeetingBank meeting or a 4-meeting AMI series) in one call; the "
          "tracker reads 1000-word windows. If direct under-extracts on long input, its recall should be lower "
          "on long documents, or fall in the later meetings of a series. Recall under `match`, pooled over 3 "
          "runs; predictions per run; words without speaker labels.", ""]
    dev_spec = json.loads(DEV_SPEC.read_text(encoding="utf-8"))
    dev_uids, dev_texts = load_texts(dev_spec)
    dev_tnorm = {u: norm(t) for u, t in dev_texts.items()}
    RD = {s: [rescore(r, dev_tnorm) for r in dev_spec["groups"][s]] for s in ("direct", "tracker")}
    words = lambda tx, u: len(LABEL_PREFIX.sub("", tx[u]).split())
    rows, res["long_input_docs"] = [], {}
    for split, RR, tx in (("DEV", RD, dev_texts), ("TEST", R, texts)):
        drows = []
        for k, x0 in enumerate(RR["direct"][0]):
            doc = x0["doc"]
            n_gold, cells = len(x0["golds"]), []
            for s in ("direct", "tracker"):
                xs = [next(x for x in rs if x["doc"]["name"] == doc["name"]) for rs in RR[s]]
                m = sum(len(x["d"]["match"]["pairs"]) for x in xs)
                pr = sum(len(x["preds"]) for x in xs)
                res["long_input_docs"].setdefault(f"{split} {doc['name']}", {})[s] = {
                    "recall": m / (len(xs) * n_gold) if n_gold else None, "pred": pr / len(xs)}
                cells += [f"{pr / len(xs):.1f}", pct(m, len(xs) * n_gold)]
            w = sum(words(tx, u) for u in doc["uids"])
            drows.append((w, [split, doc["name"], "AMI series" if doc["corpus"] == "ami" else "MeetingBank", w, n_gold] + cells))
        rows += [r for _, r in sorted(drows, key=lambda z: z[0])]
    L += ["**Per document**, shortest first:", ""]
    L += table(["Split", "Document", "Kind", "Words", "Gold", "direct pred", "direct recall", "tracker pred",
                "tracker recall"], rows) + ["", "**Per meeting of each AMI series:**", ""]
    rows, res["long_input"] = [], {}
    for split, RR, us, tx in (("DEV", RD, dev_uids, dev_texts), ("TEST", R, uids, texts)):
        for u in sorted(x for x in us if x[:2] == "ES"):
            n_gold = len(GOLD.get(u, []))
            cells = []
            for s in ("direct", "tracker"):
                m = sum(x["d"]["match"]["per_meeting"].get(u, {}).get("n_matched", 0) for rs in RR[s] for x in rs)
                pr = sum(x["d"]["match"]["per_meeting"].get(u, {}).get("n_pred", 0) for rs in RR[s] for x in rs)
                k = len(RR[s])
                res["long_input"].setdefault(u, {})[s] = {"recall": m / (k * n_gold) if n_gold else None, "pred": pr / k}
                cells += [f"{pr / k:.1f}", pct(m, k * n_gold)]
            rows.append([split, u, words(tx, u), n_gold] + cells)
    L += table(["Split", "Meeting", "Words", "Gold", "direct pred", "direct recall", "tracker pred", "tracker recall"], rows) + [""]

    # ---- 8. examples
    rng = random.Random(0)
    L += ["## 8. Examples (random, seed 0)", "",
          "Format: owner | action object | force | status | deadline | \"evidence\". From direct and tracker "
          "runs unless marked.", ""]
    ex_res = {}

    def add(title, items, fmt):
        nonlocal L
        picks = sample(items, 3, rng)
        ex_res[title] = [fmt(*it[1:]) for it in picks]
        L += [f"**{title}**", ""] + [f"- {t}" for t in ex_res[title]] + [""]

    miss_items = defaultdict(list)
    for s in ("direct", "tracker"):
        for rs in R[s]:
            for g in missed_and_extra(rs, "match", found, dropped)[0]:
                miss_items[agreement_label(found, g)].append((gkey(g), s, g))
    add("Missed, although both annotators had it", miss_items["agreed (both annotators)"],
        lambda s, g: f"[{s}, {g.uid}] gold: {rec(g)}")
    add("Missed, and only one annotator had it", miss_items["one annotator"],
        lambda s, g: f"[{s}, {g.uid}] gold: {rec(g)}")
    ex_items = defaultdict(list)
    for s in ("direct", "tracker"):
        for run in extras[s]:
            for cat, p, near, hum in run:
                ex_items[cat.split(" (")[0]].append((rec(p), s, p, near, hum))
    add("Extra prediction, no counterpart", ex_items["no counterpart"],
        lambda s, p, near, hum: f"[{s}, {p.uid}] system: {rec(p)}")
    add("Extra prediction, contested (an annotator had it, adjudication dropped it)", ex_items["contested"],
        lambda s, p, near, hum: f"[{s}, {p.uid}] system: {rec(p)}<br>first pass: {rec(hum)}")
    add("Extra prediction, near miss", ex_items["near miss"],
        lambda s, p, near, hum: f"[{s}, {p.uid}] system: {rec(p)}<br>closest gold: {rec(near)}")
    pair_items = defaultdict(list)
    for s in ("direct", "tracker"):
        for rs in R[s]:
            for x in rs:
                for (i, j, _), f in zip(x["d"]["match"]["pairs"], x["d"]["match"]["fields"]):
                    p, g = x["preds"][i], x["golds"][j]
                    if {p.commitment_force, g.commitment_force} == {"intention", "firm_commitment"}:
                        pair_items["force"].append((rec(p), s, p, g))
                    if not f["owner_relaxed"]:
                        pair_items["owner"].append((rec(p), s, p, g))
                    if not f["status"]:
                        pair_items["status"].append((rec(p), s, p, g))
    two = lambda s, p, g: f"[{s}, {g.uid}] system: {rec(p)}<br>gold: {rec(g)}"
    add("Force error: intention vs. firm commitment", pair_items["force"], two)
    add("Owner error", pair_items["owner"], two)
    add("Status error", pair_items["status"], two)
    add("Revision not linked (both versions found, no link)", link_examples,
        lambda s, x, j, t: f"[{s}, {x['golds'][j].uid}] gold old: {rec(x['golds'][t])}<br>gold new: {rec(x['golds'][j])}")
    res["examples"] = ex_res

    (OUT / "errors.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / "errors.json").write_text(json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'errors.md'} and {OUT / 'errors.json'}")


if __name__ == "__main__":
    main()
