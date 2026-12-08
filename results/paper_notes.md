# Notes for the final report

A running list of what the paper must say, with where the numbers and evidence live. Written by
hand as the work happens; newest decisions are dated. ★ = ask the annotators to confirm or
elaborate before it goes in the paper.

## Decision log (for the discussion and limitations sections)

Every choice that shaped the results: what we did, why, and what it costs. Details and numbers
are in the sections below.

**Data and gold**
1. **No calibration round before annotation;** the rules were settled during adjudication
   instead. *Cost:* the first-pass agreement (record F1 0.574) was measured with the draft guide,
   before the rules were final; say so when reporting it.
2. **The midterm gold counts as annotator A's first pass** for those meetings; B labeled them
   blind. Keeps the earlier work and still gives two independent passes. The midterm gold is
   kept unchanged as `gold_midterm.json`, so midterm runs stay reproducible.
3. **Denver 06152020 dropped from the gold** (Dec 8): it was never adjudicated. It stays in the
   agreement numbers, since both annotators labeled it. *Cost:* 24 gold meetings, not 25.
4. **Owner of "we should..." (Dec 8; confirmed by the annotators):** `unknown` in MeetingBank, `Team` in AMI. In a council,
   "we" can mean the council, the city, staff or the public; in AMI it is always the project
   team. The gold already followed this, so nothing was re-annotated; it is now written in
   `data/gold/README.md` (rule 3) and in the final prompt.
5. **Synthetic revision set dropped** (Dec 8). AMI gives 62 real gold revisions, 48 across
   meetings, which answers the "no revisions in the data" feedback with real data. *Cost:* no
   controlled set where the revision types are known by construction.

**Evaluation**

6. **A document is one MeetingBank meeting or a whole AMI series** (4 meetings), because 48 of
   the 62 gold revisions cross meetings. Scoring is still per meeting.
7. **Evidence counts as supported anywhere in the document** (found during DEV): AMI records
   quote several meetings (a task set in meeting a, reported done in meeting c).
8. **Two matchers, both reported.** `match2` (owner + action + object, no evidence) answers the
   professor's point that evidence matching is unfair to summarize-then-extract, which quotes
   its summaries. It was calibrated on the annotators' first passes only, before any system
   output existed.
9. **No human check of the matchers on system output** (Dec 8; the planned "H5" was dropped).
   Both matchers are automatic and imperfect. A human check would only matter if it led us to
   change a threshold, and changing one after seeing system output would be tuning on the
   output. Instead, the settings come from the human calibration, were frozen before TEST, and
   the conclusions are checked under both matchers (on DEV they rank the systems the same way).
   *Limitation:* we don't measure how often either matcher agrees with people on system output.
   (A blind y/n worksheet of 119 borderline DEV pairs was built and is in commit `d1ffa2d`.)
10. **Every setting is run 3 times;** report the mean and range, and a paired bootstrap that
    pools the runs per meeting. gpt-6-luna takes no temperature, and identical runs differ by
    ±0.03–0.07 F1, so single-run differences of a few points are noise.

**Model and prompts**

11. **gpt-6-luna, reasoning effort high, for all three systems** (Dec 8). It had the best DEV F1
    in a one-run comparison of six models (0.762), at 1/7 the cost of the runner-up (terra,
    0.741). The top four overlap within noise. One model for all systems means differences come
    from the system design. *Caveat:* the prompt was developed with the luna models.
12. **Final prompt `direct_v7` instead of `direct_v5`** (Dec 8): the prompt should state the
    team's labeling convention (#4). MeetingBank owner accuracy 0.26 → 0.83. *Cost:* `match` F1
    −0.045 (p = 0.03); no difference under `match2`.
13. **`direct_v6` rejected:** rewording the two `Team` lines lost AMI team plans, so v7 adds one
    bullet and leaves the AMI text alone. Small wording changes move results; worth a sentence.
14. **Tracker: `tracker_v4`, 1000-word windows + 200 words of context** (Dec 8). Each of the 4
    prompt versions fixed one error pattern seen on DEV. On ES2010 (with `tracker_v3`),
    1000-word windows were both better than 400 (F1 0.62 vs. 0.60) and cheaper.
15. **Summarize-then-extract got no system-specific tuning** (summary prompt `summary_v1`
    unchanged; extraction uses the direct prompt), while direct went through 5 prompt versions
    and the tracker 4 plus the window size. *Caveat:* part of its gap may be tuning effort.

**TEST protocol**

16. **Freeze before TEST** (Dec 8, `results/freeze/`): model, prompt fingerprints, tracker
    windows, scoring thresholds, gold hash. Every TEST run is checked against it. After the
    freeze nothing changes: a TEST result that looks wrong is reported, not re-run, and a bug
    fixed after the freeze is reported as a fix. Each run records its git commit; for TEST
    runs the check confirms that `src/`, `config.yaml` and the gold were the frozen ones (added
    in the pre-TEST check, Dec 8). Before TEST, a mock dry run (no API calls; the mock echoes
    the gold, so it shows nothing about the systems) put all three systems, the scoring, the
    comparison table and the freeze check through all 15 TEST meetings without errors. One gap,
    found during that run: the mock reads the meeting ID up to the first space
    (`src/model.py`, `MockModel`), so for `SeattleCityCouncil_09242018_Res 31841` the mock
    tracker returned nothing. This affects mock mode only: the real TEST runs processed that
    meeting (tracker 3.7 predictions per run, recall 1.00). Not fixed, since changing `src/`
    after the freeze for a mock-only issue was not worth a re-freeze.
17. **TEST: 3 runs of each system** (Dec 8, ~$0.50): mean and range, paired bootstrap over the
    15 TEST meetings, both matchers.
18. **Output cap raised from 32,000 to 100,000 tokens before TEST** (Dec 8; freeze rewritten).
    Found in the pre-TEST check: the direct system used up to 26,937 of 32,000 output tokens on
    ES2010 (mostly reasoning), and one earlier DEV run (`direct_v5`, rep1) hit the cap and was
    saved only by the parse retry. ES2006 is 1.5× ES2010 (25.2k words, 68 gold records), so a
    cut-off answer there could lose half of the TEST gold. The cap only cuts output off, and the
    final DEV runs never reached it, so their results stand. The provider's maximum is 128,000.
    *Afterwards:* on TEST the largest output was 27,347 tokens, so the old cap would not have
    been reached either; the change removed a risk but changed no result.
19. **TEST analysis plan, fixed before TEST** (Dec 8; decision rule confirmed by the team):
    - Per system, mean (min–max) over 3 runs: P/R/F1 under both matchers, overall and per
      corpus; revision-link F1 and cross-meeting link recall; named-owner and status accuracy;
      cost. All are columns of `src/compare_runs.py` (the `match2` P/R, per-corpus `match2`,
      cross-meeting and named-owner columns were added in the second pre-TEST check, before
      any TEST run; the DEV tables were regenerated and none of their numbers changed).
    - All three pairs compared with the paired bootstrap over the 15 TEST meetings (10,000
      resamples, seed 0, runs pooled per meeting), under both matchers.
    - **Decision rule (confirmed): a difference is claimed only if its 95% CI excludes 0 under
      both matchers;** otherwise we say no difference was detected. Three comparisons, no
      correction for multiple comparisons (say so).
    - Revision links (44 gold links in TEST, 31 across meetings) are compared descriptively
      only (mean and range over runs). No significance test is planned for them, so the paper
      claims no difference in links, only describes them.
    - *Caveats to state:* TEST gold is 80% AMI (109 of 137 records; DEV: 56%), so overall
      numbers mostly reflect AMI; MeetingBank TEST is small (28 records in 7 meetings, one with
      a single record) and noisy. AMI meetings in a series are one document and not
      independent, so the meeting-level bootstrap makes the CIs somewhat too narrow.
    - A run that fails for an API or network reason is re-run and the failure reported; a
      completed run is never replaced.

**After TEST: secondary analyses** (Dec 8; `python -m src.test_analysis` →
`results/test/analysis.md`; offline, no run or score changed, every result reported whichever
way it came out)

20. **We computed everything the midterm report promised beyond record F1:** all field
    accuracies and κ, the force confusion matrix (RQ1), evidence P/R/F1 (RQ2), completion and
    revisions by kind of change (RQ3), and DEV vs. TEST for every metric (RQ4). Why: the midterm
    committed to these, and graders check the final report against it. They are secondary: the
    primary claims stay those of #19. Cancellation (RQ3) can't be measured: TEST has one
    cancelled record.
21. **Evidence P/R/F1 is computed on `match2` pairs only.** `match` pairs records partly by
    evidence overlap, so evidence F1 on its pairs would be inflated. Quotes are mapped to the
    transcript sentences they cover (a sentence counts if the aligned quote covers at least a
    third of the shorter of the two); all 137 TEST gold records map to at least one sentence.
    Not meaningful for summarize-then-extract, which quotes its summaries.
22. **The midterm's hypothesis (i) is tested as a secondary analysis, on like-for-like
    records.** The midterm planned paired tests for owner, condition, timing, revision and
    completion accuracy. A system's field accuracy is normally measured on its own matched
    pairs, which differ between systems, so the tests compare **only the gold records both
    systems matched**. Links are tested under both matchers. Same decision rule as #19. This
    supersedes the "links described only" line in #19: the midterm had planned a test, so we
    ran it, and report it as secondary.
23. **Robustness checks added after TEST**, and labeled as such: every comparison re-run with
    both thresholds at 0.5 and 0.7 (frozen: 0.6), and a 95% CI on each system's own F1 (runs
    pooled). Uncertainty accuracy is reported but flagged as unreliable, since the annotators'
    own κ on it was ≈ 0.

**After TEST: error analysis** (Dec 8; `python -m src.error_analysis` →
`results/test/errors.md`; offline)

24. **Errors are sorted into the midterm's categories, and the annotators' first passes are
    used to separate genuine ambiguity from extraction failure.** The midterm promised exactly
    this split. A missed gold record counts as "agreed" if both annotators had it in their
    first pass, "one annotator" if only one did. An extra prediction is a duplicate (second
    record for a gold record already found), contested (an annotator had it, the adjudication
    dropped it), a near miss (best score 0.4–0.6), or has no counterpart. The 0.4 cut-off for
    "near miss" is our choice; it only splits the extra predictions into kinds and changes no
    score. First passes are read only (tag `first-pass`; unchanged since). Examples in the
    report are drawn at random (seed 0), not picked, so they can be quoted without
    cherry-picking.
25. **Owner naming convention: a post-hoc sensitivity check.** The error analysis showed that
    most of the tracker's owner errors on AMI are participants' names ("Maarika") where the gold
    uses the role ("User Interface"). The gold convention (`data/gold/README.md`) is the role.
    The prompts say to use a person's name if one is said and the role if not, which leaves AMI
    participants who say their names open. Mapping each name to the role of the speaker who
    introduces themselves with it (6 names, each with its transcript line in the report), and
    redoing the named-owner test, explains the frozen "direct better on named owner" result.
    The frozen scoring stays the reported result; the check is labeled post hoc and not
    counted as a test. Cost: a prompt/gold mismatch we did not catch on DEV, because DEV's AMI
    series (ES2010) has no introductions. It would affect `match2` (owner weight 0.2) too, but
    only by raising the tracker's and direct's scores, so it cannot change any verdict.

**After TEST: tests and demo** (Dec 8)

26. **Automated tests and a repeatable demo were added after TEST,** because the final rubric
    (engineering track) asks for them; `src/` was not changed. 94 pytest tests (about 25 s, no
    API key or network: the model and HTTP calls are faked) cover the schema and parser, both
    matchers and the metrics, the tracker's rules (12 kinds of rejected operation), failure handling (parse retry,
    API retries, cost cap), scoring with cross-meeting links, the gold and splits, the freeze
    check on every TEST run, re-scoring each saved TEST run to its exact reported numbers, and
    the whole pipeline in mock mode. All passed; no bug in `src/` was found (one test was wrong
    and was fixed). `python demo/demo.py` shows the tracker accepting and rejecting scripted
    operations, the mock pipeline for each system, and the TEST results reproduced; its output
    is the same on every run. Not covered by a test: real model calls (by design: they cost
    money and are not repeatable; the `--live` demo option runs one, not run here).

**Writing the report** (Dec 8)

27. **Report figures come from files, not retyped numbers.** The data plots (Figs. 3–5 and the
    force confusion matrix) are drawn by `reports/final/figures/make_figures.py` from
    `results/test/`; the script stops if the result files disagree with each other. Figs. 1–2
    are TikZ (`figures/fig1_tikz.tex`, `fig2_tikz.tex`); Fig. 1's example (ES2006, C003) was
    checked against the gold and the first TEST run of each system, and shows an honest oddity:
    the evidence matcher pairs a *different* summarize-then-extract record with gold v1, and pairs
    that system's (real) completion of the commitment with another gold record, so its predicted
    link is not credited. PaperBanana (an image model) was tried for Figs. 1–2 for a side-by-side
    comparison with TikZ: $1.97 of OpenRouter credit (key usage 2.404 → 4.379; about $0.62
    left), 15 candidates, best two kept locally in the git-ignored `planning/paperbanana_candidates/` (not in the repo). Its
    Fig. 1 shows a quote that is not in the transcript ("the Project Manager assigns roles") and
    a simplified summarize-then-extract row; its Fig. 2 looks better than the TikZ one but writes
    "Meeting a, b, c, etc." (a document is one council meeting or a 4-meeting series),
    "Mark_Uncertain", and confusing revision_of arrows at the store. The paper uses TikZ for
    both (every label checkable and editable) unless the authors choose otherwise; if a
    PaperBanana image is used, the AI Use Statement must say so.
28. **Bibliography rebuilt and checked entry by entry** (`reports/final/references.bib`, 35 entries;
    notes in `reports/final/related_work_notes.md`): each against the paper's own record (ACL
    Anthology, Crossref/DOI, arXiv, PubMed). Two choices: AMI cited as 2005 (the workshop year,
    as QMSum and MeetingBank cite it; Springer printed the volume in 2006), and Lin et al. 2018
    with all six authors, as the paper's own correction footnote asks. One related-work claim was
    corrected while drafting: Heck et al. 2023 evaluate ChatGPT as a zero-shot tracker; they do
    not propose the "model proposes, code stores" design, so the paper no longer credits them for it.
29. **Per-system TEST F1 intervals in these notes were stale** (they predated the sorted-meeting
    fix in `src/test_analysis.py`) and were corrected to `results/test/analysis.md`, which never
    changed. Found by the figure script's cross-checks. Differences were 0.001–0.003 at the
    interval ends; no verdict depends on them.
30. **The draft was checked by two independent reviews** (a number trace of ~370 numbers against
    `results/`, and a rubric/overclaiming review) and revised. Main changes: the template's
    `[preprint]` option instead of `[accepted]` (which prints "Proceedings of ICML 2027", false
    for a course report); the frozen named-owner result (direct better under both matchers) is
    reported before the post-hoc name mapping, and the mapping's other effect (tracker better than
    summarize-then-extract) is reported too; "does not beat" became "we detect no difference";
    post-hoc analyses are labeled where they appear; unequal tuning and the adjudication rules in
    the prompts (written with TEST meetings in view) are stated as limitations; calls, tokens and
    total cost ($2.37 logged) are reported; reused software is listed; the midterm requirements
    are tabulated (Appendix C). Corrections: API errors are *tried* up to 5 times (4 retries;
    README fixed too); summaries are about 120–260 words (116–262 measured), not 120–250; the
    earlier tracker issued 7–13 completions on ES2010, not "half"; in ES2006 direct's lowest
    recall is the last meeting, so a position effect is not ruled out there.
    The authors kept TikZ for both diagrams, and did not clear the two dropped items (synthetic
    revision set, tracker ablation) with the instructor; the paper states them with the reasons.
    Fig. 5(b)–(c) were recoloured from grays to the palette's slots 4–8 (validated for
    colour-blind separation), so the kinds of outcome are easy to tell apart and never share a
    hue with a system.

## Data and gold

- **24 meetings, 224 gold records.** `DenverCityCouncil_06152020_20-0488` was labeled by both
  annotators but never adjudicated, so it is excluded from the gold (it still counts in the
  agreement numbers). → `results/gold/report.md`, `config.yaml` (`excluded`).
- **Splits** (fixed Dec 8, `config.yaml`): DEV = 5 MeetingBank meetings + AMI series ES2010
  (9 meetings, 87 records, 18 revision links, 17 cross-meeting); TEST = 7 MeetingBank + ES2006 +
  ES2007 (15 meetings, 137 records). TEST is run once, after the freeze.
- **No LLM pre-labeling; only humans edit the gold.** `src/validate_gold.py` checks it, and
  `src/build_gold.py` builds `data/gold/gold.json`.
- **Adjudication process** (confirmed by the annotators, Dec 8): the first passes differed
  because the rules did not cover enough cases. After comparing their labels, the annotators
  wrote rules for the cases they had not thought of, agreed on the rules together, then revised
  their labels to match. The time it took was not measured: the paper gives the plan's
  estimate, about 3–5 hours together, and calls it an estimate (decided Dec 8).
  → `data/gold/README.md`, `results/gold/report.md`.
- **MeetingBank owner convention** (decided Dec 8; confirmed by the annotators, reason included): in MeetingBank, "we should..." or "we need
  to..." with no named doer gets owner `unknown`, because "we" can mean the council, the city,
  staff or the public. In AMI "we" is always the project team, so it stays `Team`. The gold
  already followed this (0 `Team` owners in DEV MeetingBank gold, 26 `unknown`); a sub-bullet
  under rule 3 in `data/gold/README.md` now says so (a human edit).
- **Licenses** (official pages, checked Dec 8):
  - AMI Meeting Corpus: CC BY 4.0 ("The AMI corpus and its annotations are released under the
    Creative Commons Attribution 4.0 license", groups.inf.ed.ac.uk/ami/corpus/license.shtml).
  - QMSum (our source of the AMI transcripts): MIT, per its GitHub repo (Yale-LILY/QMSum). The
    repo does not say how that applies to the AMI transcripts it contains, so we cite AMI too.
  - MeetingBank: **the official pages disagree.** Zenodo record 7989108 says CC BY 4.0; both
    Hugging Face pages (`huuuyeah/meetingbank`, `lytang/MeetingBank-transcript`, the one we use)
    say CC BY-NC-SA 4.0; the project site's license page (meetingbank.github.io/license) says
    CC BY-NC-ND 4.0. None separates transcripts from audio/video.
  - What to write: the datasets' licenses as stated, noting MeetingBank's three. Our use fits
    the most restrictive one (CC BY-NC-ND): non-commercial research, cited, and the MeetingBank
    transcripts in the repo keep the released wording (`transcripts_txt/` only puts each turn
    on its own line). Our annotations are our own work and quote short spans.
    Not legal advice; the dataset authors are the ones who could settle it.

## Evaluation

- A **document** is one MeetingBank meeting or one whole AMI series (4 meetings), so systems can
  link revisions across meetings; predictions are placed in the meeting where their evidence is
  found, and scoring is per meeting. → `src/run.py`, `src/score.py`.
- **Two matchers.** `match`: evidence + action/object (threshold 0.6). `match2`: owner + action +
  object, no evidence; its weight (0.2) and threshold (0.6) were calibrated on the annotators'
  first passes only, before any system output existed. Human A–B record F1: 0.574 under
  evidence matching, 0.563 under `match2`. → `results/match2_calibration/`.
- **Evidence is checked against the whole document**, not one meeting: AMI records quote several
  meetings (a task set in meeting a, reported done in meeting c). Found during DEV development.
- **Summarize-then-extract quotes the summary**, so its evidence is "unsupported" by design and
  `match` understates it; `match2` is the fair matcher for that system.
- **CIs:** bootstrap over meetings (1000 resamples, seed 0). Planned for TEST: paired bootstrap
  over meetings (10,000 resamples) on system differences.
- **Matchers were frozen before TEST** as calibrated (`results/freeze/freeze.md`); no human
  check on system output (decision log #9). Robustness argument for the paper: the system
  ranking is the same under both matchers (DEV: direct ≈ tracker ≫ summarize under `match` and
  `match2`; check again on TEST).

## Prompt development (DEV only)

- `direct_v2` = midterm prompt, unchanged. `direct_v3` = v2 + the adjudication rules + multi-meeting
  documents. Two rounds of error analysis with `luna-low` (~$0.01 a run): DEV F1 0.34 → 0.63 →
  0.70; revision-link F1 0 → 0.50 → 0.63. → `results/model_selection/report.md` §0,
  `results/model_selection/findings.md`.
- The **model comparison used `direct_v5` for every model**, so it is a fair comparison.
- Caveat: the prompt was developed on DEV with the luna models, which may favor them slightly.
- Every run's `config.json` holds `prompt_sha256`, a fingerprint of the exact prompt text.

## Model choice (Dec 8): gpt-6-luna, reasoning effort high

- DEV F1 (one run each, `direct_v5`): luna-high 0.762, terra 0.741, luna-low 0.698, haiku 0.672,
  sol 0.508, gpt-4o-mini 0.231. The top four overlap; luna-high costs 1/7 of terra.
- **A bigger model is not better:** sol over-extracts (216 predictions for 87 gold), turning design
  ideas into commitments. The hard part is the annotation boundary, not reading.
- **Professor's question (midterm `[]` outputs):** the cause was both the prompt and the model.
  DEV MeetingBank F1: gpt-4o-mini 0.35 (old prompt) → 0.19 (new); luna-low 0.37 (old) → 0.71
  (new). → `results/model_selection/findings.md`.

## Final prompt (Dec 8): `direct_v7` = `direct_v5` + the MeetingBank owner convention

→ `results/dev_final/prompt_choice.md` (all numbers, generated), `src/prompt.py` (texts).

- **The comparison used `direct_v5`; the final prompt `direct_v7` adds one owner convention that
  the comparison revealed.** The paper can say: "after choosing the model, we added one rule
  found in the comparison's error analysis (MeetingBank owners), checked on DEV with repeated
  runs."
- The models followed the written guideline ("whole group → `Team`") and put `Team` on council
  suggestions, where the gold has `unknown`: luna-high's MeetingBank owner accuracy was 0.26.
- **First attempt (`direct_v6`) failed**, which is worth a sentence on prompt sensitivity: it
  reworded the two `Team` lines and lost AMI team plans (ES2010 F1 0.70 vs. 0.79 on average;
  `Team` first versions found 23 of 51 vs. 35 of 51 over 3 runs each). `direct_v7` instead adds
  one bullet and leaves the AMI text as it was.
- **Trade-off, mean over repeated luna-high DEV runs (v5: 4 runs, v7: 3):**

  | | v5 | v7 |
  |---|---|---|
  | `match` F1 | 0.732 (0.700–0.762) | 0.687 (0.674–0.699) |
  | `match2` F1 (includes owner) | 0.662 | 0.659 |
  | Owner accuracy, MeetingBank | 0.26 | 0.83 |

  Chosen: v7, because the prompt should state the labeling convention the team uses. Every v5
  run beat every v7 run on `match` F1, though only by 0.001 at the closest. Paired bootstrap
  over the 9 DEV meetings (runs pooled): `match` v5 − v7 = +0.045 [+0.005, +0.074], p = 0.03;
  `match2` +0.005 [−0.050, +0.040], p = 0.77. So the extraction cost is real but small, and with
  owners counted there is no difference.

## Run-to-run variance (state in the paper)

- gpt-6-luna is a reasoning model and takes no temperature, so identical runs differ. Spread
  of DEV F1 over identical runs: 0.700–0.762 (4 runs, v5). ES2010 alone: 0.695–0.833 (6 runs).
  → `results/dev_final/prompt_choice.md`.
- So single-run differences of a few points are noise. Plan for TEST: run each system 3 times
  and report the mean and range, plus the paired bootstrap over meetings.

## Systems: development on DEV

- **Summarize-then-extract:** the summaries are short (120–250 words per meeting), and recall
  falls. Three DEV runs with v7: `match2` F1 0.336 / 0.429 / 0.444 (mean 0.403) vs. 0.659 for
  the direct baseline. Recall suffers most on MeetingBank (`match2` recall 0.21–0.29 vs.
  0.27–0.45 on AMI): a summary keeps decisions and main topics and drops the council's many
  "I'd like to see..." suggestions. The summary step is random too, so this system varies
  more between runs. (A first run with the v6 extraction prompt: `match2` F1 0.465.)
- **Tracker** (operations validated in code, versions in SQLite). Four prompt versions, each
  fixing one error pattern seen on DEV. Window: 400 words + 120 of context at first, 1000 + 200
  in the end. → `results/dev_final/tracker_choice.md`.
  1. `tracker_v1` (King County test) found 19 of 20 gold records but created 26 extra ones,
     almost all vague council remarks labeled suggestions ("I think it's important that...").
     Reading a small window, the model cannot tell whether a remark ever becomes a task.
     `tracker_v2` tells it to wait for a concrete task: King County F1 0.585 → 0.727.
  2. Full DEV with v2: AMI precision 0.30 (139 records for 49 gold): agenda talk ("we're gonna
     make a project plan"), design ideas tossed around, plans revised at every new detail.
     On ES2010: larger windows alone F1 0.45 → 0.50; `tracker_v3` (agenda talk and loose ideas
     are not commitments; revise only real changes) → 0.60, and 0.62 with 1000-word windows.
  3. Full DEV with v3: F1 0.64 but **revision links 0.26** (direct: 0.60). It issued 7–8
     complete operations where the gold has 14 completions. **In AMI, completion is mostly
     implicit**: at the next meeting the person presents the work they were given, without
     saying "done". A model that sees the whole series infers it; one that reads window by
     window misses it. `tracker_v4` says so: ES2010 F1 0.62 → 0.73, links 0.29 → 0.76.
  - Code validation rejected very few operations: 0 of 45 and 1 of 25 in the King County tests;
    in the 3 final DEV runs 2 of 97, 1 of 107 and 1 of 94 (evidence not found in the
    transcript, or a completion whose evidence was not in the new lines). So the validation
    layer mostly guarantees properties (grounded evidence, valid targets, explicit versions)
    rather than catching many errors.

## The three systems on DEV (final settings, 3 runs each) → `results/dev_final/systems.md`

| | `match` F1 | `match2` F1 | MeetingBank F1 | AMI F1 | Link F1 | Status acc | Cost / run |
|---|---|---|---|---|---|---|---|
| direct (`direct_v7`) | **0.687** | **0.659** | 0.640 | **0.728** | **0.60** | **0.91** | $0.028 |
| tracker (`tracker_v4`, 1000 words) | 0.670 | 0.652 | **0.681** | 0.662 | 0.53 | 0.84 | $0.045 |
| summarize-then-extract | 0.351 | 0.403 | 0.283 | 0.407 | 0.15 | 0.63 | $0.015 |

- Paired bootstrap over the 9 DEV meetings (runs pooled): direct vs. tracker not different
  (`match` +0.016 [−0.039, +0.076], p = 0.55; `match2` p = 0.82); both beat
  summarize-then-extract by 0.25–0.34 F1 (p < 0.001).
- DEV tuned all three systems (direct: 5 prompt versions; tracker: 4 versions + window size;
  summarize-then-extract: none beyond the shared extraction prompt), so DEV numbers are
  optimistic. TEST decides.

## The three systems on TEST (run once, Dec 8) → `results/test/systems.md`

Run once after the freeze, 3 runs per system, all 9 in parallel from commit `dbea2f3`. All 9
passed `python -m src.freeze check` (settings, prompt fingerprints, gold hash, and git: frozen
code, no uncommitted changes). No cut-off outputs (largest 27,347 tokens), no parse failures,
no retries, no invalid records. Mean (min–max) over the 3 runs:

| | `match` F1 | `match2` F1 | MeetingBank F1 | AMI F1 | Link F1 | Cross-mtg link R | Named owner acc | Status acc | Cost / run |
|---|---|---|---|---|---|---|---|---|---|
| direct | 0.585 (0.565–0.611) | 0.534 (0.524–0.551) | 0.567 | 0.592 | **0.30** | **0.37** | **0.80** | **0.82** | $0.045 |
| tracker | **0.634** (0.623–0.651) | **0.552** (0.529–0.589) | **0.568** | **0.649** | 0.27 | 0.32 | 0.66 | 0.71 | $0.096 |
| summarize-then-extract | 0.260 (0.227–0.283) | 0.347 (0.314–0.386) | 0.258 | 0.260 | 0.06 | 0.04 | 0.72 | 0.43 | $0.039 |

**Planned comparisons** (paired bootstrap over the 15 TEST meetings, runs pooled; rule from
decision log #19: claim a difference only if the 95% CI excludes 0 under both matchers):

| Comparison | `match` A − B [95% CI] | `match2` A − B [95% CI] | Verdict |
|---|---|---|---|
| direct − summarize-then-extract | +0.325 [+0.252, +0.398] | +0.185 [+0.146, +0.228] | **direct better** |
| tracker − summarize-then-extract | +0.374 [+0.273, +0.463] | +0.204 [+0.133, +0.268] | **tracker better** |
| direct − tracker | −0.048 [−0.104, +0.011], p = 0.12 | −0.019 [−0.067, +0.046], p = 0.52 | **no difference detected** |

(Pooled F1 in the bootstrap: direct 0.586 / 0.534, tracker 0.634 / 0.553, summarize 0.261 /
0.348; it pools the runs' counts, so it can differ from the mean of runs in the third decimal.)

**Descriptive observations (not tested; for the results and discussion sections):**
- **Direct vs. tracker:** every tracker run beat every direct run on `match` F1 (0.623–0.651
  vs. 0.565–0.611), but not on `match2` (ranges overlap), and the CI includes 0, so by the
  rule we claim no difference. The tracker predicts more (150 vs. 119 records for 137 gold):
  higher recall (0.664 vs. 0.547), slightly lower precision (0.607 vs. 0.630). Its edge is on
  AMI (F1 0.649 vs. 0.592), not MeetingBank (0.568 vs. 0.567). One possible reason, to check
  in the error analysis: direct reads a whole series (ES2006: 25k words) in one call and
  under-extracts (on DEV it predicted 93 for 87 gold; on TEST 119 for 137), while the tracker
  reads 1000-word windows.
- **Direct is better on the fields of matched pairs:** named-owner accuracy 0.80 vs. 0.66,
  status accuracy 0.82 vs. 0.71 (force equal, 0.73).
- **Revision links are hard for every system:** link F1 0.30 / 0.27 / 0.06, cross-meeting link
  recall 0.37 / 0.32 / 0.04 (direct / tracker / summarize), far below DEV (direct 0.60,
  tracker 0.53). The tracker, built to follow commitments over time, does not link revisions
  better than reading the whole series at once (secondary test below: no difference).
- **Summarize-then-extract is far behind even under `match2`** (0.347): the summaries drop
  commitments (`match2` recall 0.30). Its status accuracy is 0.43.
- **DEV → TEST (`match` F1):** direct 0.687 → 0.585, tracker 0.670 → 0.634, summarize 0.351 →
  0.260. Direct had the most DEV tuning (5 prompt versions) and dropped most, consistent with
  DEV numbers being optimistic (#15); TEST also has more AMI (80%) and a longer series. The
  two causes can't be separated.
- **Robustness (decision log #9):** both matchers rank the systems the same way on TEST
  (tracker ≥ direct ≫ summarize). On DEV it was direct ≥ tracker ≫ summarize: the order of the
  top two flips between splits, consistent with no real difference between them; "both ≫
  summarize-then-extract" holds everywhere.
- **Reference point:** the annotators' first passes agreed at record F1 0.574 (`match`, draft
  rules). Systems on TEST reach 0.585–0.634 against the adjudicated gold. Not the same
  comparison (humans vs. each other, systems vs. gold), so mention with that caveat only.
- **Tracker validation on TEST:** 10 of 460 operations rejected (7 creates and 2 completions
  whose evidence was not in the transcript, 1 revision of a cancelled record). As on DEV, the
  validation layer guarantees properties more than it catches errors.
- **Cost and time per run:** direct $0.045, ~8 min; summarize $0.039, ~7 min; tracker $0.096,
  ~18 min. TEST total $0.540 (9 runs).

### TEST secondary analyses → `results/test/analysis.md` (decision log #20–#23)

- **Each system's F1, 95% CI (runs pooled):** direct 0.586 [0.536, 0.634] / `match2` 0.534
  [0.467, 0.588]; tracker 0.634 [0.568, 0.686] / 0.553 [0.453, 0.618]; summarize 0.261
  [0.179, 0.342] / 0.348 [0.276, 0.412]. (Corrected Dec 8 to `analysis.md`; the earlier values
  here predated the sorted-meeting fix in `src/test_analysis.py`.)
- **Midterm hypothesis (i) is not supported.** It said the tracker would beat both baselines
  on F1 and on owner, condition, timing, revision and completion accuracy. On the gold records
  both systems matched:
  - tracker vs. direct: **direct is better on named-owner accuracy** (0.80 vs. 0.65; −0.154
    [−0.300, −0.034] / −0.152 [−0.309, −0.018]). **But this is mostly a naming convention**
    (error analysis, decision log #25): the tracker writes AMI participants' names where the
    gold has roles; with names mapped to roles the difference is −0.033 [−0.100, +0.012] /
    −0.029 [−0.100, +0.039] (post hoc). No difference on condition, deadline
    (direct ahead under `match` only, −0.125 [−0.224, −0.034]), completion, or link F1
    (−0.030 [−0.126, +0.063]).
  - tracker vs. summarize-then-extract: no difference on any field (few shared records, e.g.
    6 for completion). Link F1 0.27 vs. 0.06: the CI excludes 0 under `match` (+0.207 [+0.087,
    +0.266]) but just not under `match2` (+0.126 [−0.002, +0.211]), so by the rule no claim.
- **Force (RQ1):** the main confusion is intention ↔ firm commitment. Direct labels 24 of 58
  gold intentions firm, and 21 of 129 firm commitments intentions (tracker: 16 of 66, 28 of
  153). Conditional promises are rare (7 gold) and mostly missed (recall 0.31–0.60). κ force
  vs. gold 0.53–0.57 for direct and tracker (annotators with each other: 0.70).
- **Completion (RQ3):** of the 39 completed gold records, direct and the tracker find ~60%
  and give the right status to ~75% of those, so ~45% end to end; summarize-then-extract 4%.
  Cancellation can't be measured (1 record).
- **Revisions by kind of change (RQ3), described only (small counts):** completion links (23)
  found by direct 52% of the time vs. tracker 38%. Deadline changes (14): the link is found
  ~30% of the time, but the new deadline is right only 5%. Reassignments: 2 links, too few.
  Force changes (11): tracker 24%, direct 3%. No clear tracker advantage on any kind of change
  except force changes (deadline changes: 33% vs. 29%, within noise for 14 links).
- **Evidence (RQ2), on `match2` pairs:** direct and tracker cite at least one of the gold's
  sentences in ~80% of matched pairs; evidence P 0.63 / 0.60, R 0.39 / 0.40, F1 0.48 / 0.48.
  Recall is lower than precision: systems quote fewer sentences than the annotators do.
  Together with the unsupported rate (direct 0.04, tracker 0.00), the answer to RQ2 is that
  the quotes are real and mostly point at the right place, but are incomplete.
- **Field accuracies (`match` pairs, mean of runs), direct / tracker / summarize:** force 0.73
  / 0.73 / 0.64, status 0.82 / 0.71 / 0.43, named owner 0.80 / 0.66 / 0.72, action 0.54 / 0.59
  / 0.36, object 0.66 / 0.63 / 0.72, deadline 0.74 / 0.68 / 0.56, condition 0.96 / 0.93 /
  0.90. Action is the weakest field everywhere (wording differs from the gold).
- **Threshold sensitivity:** the three verdicts are the same at 0.5, 0.6 and 0.7. F1 levels
  move a lot (direct `match` F1 0.661 / 0.586 / 0.510), the conclusions don't.
- **DEV → TEST (RQ4), largest drops:** link F1 (direct −0.30, tracker −0.26), force accuracy
  (−0.17 to −0.22), MeetingBank owner accuracy (−0.21 to −0.38), and direct's recall (−0.16;
  the tracker's only −0.05).

### TEST error analysis → `results/test/errors.md` (decision log #24–#25)

Counts per run, `match` unless marked; the same patterns hold under `match2` (tables in the
report).

- **Gold vs. first passes:** of the 137 TEST gold records, 68 were in both annotators' first
  passes, 65 in one, 4 in neither (written in adjudication).
- **Missed records are mostly the ones the annotators disagreed on.** Miss rate on records both
  annotators found: direct 0.28, tracker 0.24, summarize 0.69. On records only one annotator
  found: 0.62 / 0.45 / 0.87. About two thirds of direct's and the tracker's misses (69%, 65%)
  are records that only one annotator, or neither, had at first. So much of the recall gap is
  genuine ambiguity, not extraction failure; the "agreed" misses (19 / 16 per run) are the
  clear extraction failures.
- **Which records are missed:** suggestions (miss rate 0.64 / 0.53), records owned by the team
  (0.64 / 0.48) or an unknown owner (0.70 / 0.52); firm commitments the least (0.36 / 0.24).
  The softer and less attributable a commitment is, the more often it is missed, which is
  also where annotators disagree.
- **Extra predictions are almost never invented.** Of direct's 44 and the tracker's 59 extra
  predictions per run, only 1–2 match nothing at all (score < 0.4). Most are near misses
  (55–59%: the same moment, described differently enough to fall under the threshold) or
  duplicates (34–37%: a second record for a commitment already found, i.e. a split or an extra
  version). 1–3 per run are contested (an annotator had them, adjudication dropped them). The
  tracker's extras are mostly labeled "intention" (31 of 59). Together with the unsupported
  rate, the systems' main precision problem is granularity (how a commitment is cut into
  records), not hallucination.
- **Owner errors:** for the tracker, 37 of its owner errors (3 runs) are AMI participants'
  names instead of roles (direct: 10, as "Interface Designer Maarika"). With names mapped to
  roles, named-owner accuracy is direct 0.85, tracker 0.83, summarize 0.73 (`match`; frozen:
  0.80 / 0.66 / 0.72). Post hoc (decision log #25). The remaining kinds are small: real
  owner given as unknown, role given as Team, and the reverse.
- **Status errors:** direct often says "revised" where the gold says "completed" (14 pairs, 3
  runs); the tracker and summarize-then-extract often say "active" where the gold says
  "revised" (21, 29): they miss that a later version replaced the record.
- **Revision links fail mostly because a version is missed, not because of linking.** Of the
  44 gold links per run, direct misses one end of 64% and the tracker of 54%. Both ends found
  but not linked (or linked elsewhere): direct 8%, tracker 19%. Most wrong predicted links
  (22 / 27 per run) have an end that matches no gold record. So better record recall would
  help links more than a better linking step.
- **Long input:** on the longest document (ES2006, 21k words) direct predicts 50 records per
  run for 68 gold (recall 0.54); the tracker predicts 86 (recall 0.77). On ES2007 (16k words)
  0.52 vs. 0.57, on DEV's ES2010 (14k words) 0.71 vs. 0.71, and on the short MeetingBank
  meetings direct is as good or better. Direct's recall does not fall in later meetings of a
  series (ES2007c is its best meeting), so it is not a position effect; it reads the longest
  series less thoroughly overall. Three long documents only: a hint, not a test.
- **Examples** for the paper (random, seed 0, report §8): missed records both annotators had
  (e.g. "I'll put the minutes in that project documents folder"), intention vs. firm
  commitment ("And I will be uh talking to the bosses": system intention, gold firm), and a
  revision both versions of which were found but not linked (emailing presentations → putting
  them in the shared folder).

## Network and cost bookkeeping

- Every call's billed cost is logged (`usage.json`). One call failed mid-response on Dec 8
  (`IncompleteRead`); `src/model.py` now retries that too. A lost response may still be billed, so
  the OpenRouter key total can be slightly above the sum of the logs.
