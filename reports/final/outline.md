# Final report: outline and page budget (draft for approval, Dec 8)

ICML 2027 template, two columns. **Main body ≤ 8 pages**; references, appendices, the AI Use
Statement and the Impact Statement don't count (course rubric, `README.md`). Content comes from
`results/paper_notes.md`; every number in the paper must point to a file in `results/`.

Rough sizes: one full page ≈ 900–1,000 words of two-column text; a one-column figure ≈ ¼ page,
a full-width figure ≈ ⅓–½ page.

## Page budget

| § | Section | Pages | Figures / tables in it |
|---|---|---|---|
| — | Title, abstract | 0.35 | — |
| 1 | Introduction | 1.0 | **Fig. 1** (full width) |
| 2 | Related work | 0.5 | — |
| 3 | Task, data and annotation | 1.15 | **Table 1** (one column) |
| 4 | Systems | 1.5 | **Fig. 2** (full width) |
| 5 | Evaluation protocol | 0.75 | — |
| 6 | Results | 1.6 | **Table 2** (full width), **Fig. 3** (one column), **Fig. 4** (one column) |
| 7 | Error analysis | 0.85 | **Fig. 5** (full width, 3 panels) |
| 8 | Limitations and discussion | 0.3 | — |
| 9 | Conclusion | 0.1 | — |
|   | **Total** | **8.1** → trim to 8 while writing | 5 figures, 2 tables (about 2.3 pages) |

Outside the limit, in this order: Code and Artifacts, Contributions, AI Use Statement, Impact
Statement, References, Appendix.

## Sections

**Title** (proposal): *Commitments Hidden in Conversation: Tracking How Meeting Commitments Change*.

**Abstract.** Problem (commitments are made, changed, completed across meetings); data (24
meetings, 224 double-annotated records, 62 revisions, 48 across meetings); three systems on the
same model; result (both LLM systems beat summarize-then-extract by a wide margin; the tracker does
not beat reading the whole series at once; most misses are cases annotators also disagree on;
revision links are the bottleneck).

**1 Introduction.** Why commitments matter and why they are hard: they change ("plans that
change"). What existing work misses (action items as one-off detections, no versions, no
evidence). Our system: extract versioned, evidence-linked records and link revisions across
meetings. Contributions, as a list: (1) gold data with revisions across meetings, with agreement
numbers; (2) a structured incremental tracker whose model only proposes and whose code validates
and versions; (3) an evaluation designed to be fair (two matchers, decision rule fixed before
TEST, three runs, paired bootstrap); (4) results, including a negative one, and an error analysis
that separates ambiguity from failure. **Fig. 1:** one real commitment followed through an AMI
series (gold versions, with quotes), next to what each system produced.

**2 Related work.** Action items and decisions in meetings; meeting summarization (QMSum,
MeetingBank); commitments in email and dialogue; dialogue state tracking with LLMs (the tracker's
validate-in-code design); long-context memory; faithfulness and attribution (why evidence
quotes). New bibliography; every entry checked against the paper itself.

**3 Task, data and annotation.** The record (owner, action, object, force, condition, deadline,
status, evidence, `revision_of`, uncertainty) and the four force labels with one example each.
Data: 13 MeetingBank council meetings (speaker-labeled release) and 12 AMI meetings (three series
of four). Annotation: two annotators labeled everything blind; agreement (record F1 0.574, κ force
0.70, status 0.72, uncertainty ≈ 0: reported, not used); adjudication (rules written for the
uncovered cases, then labels revised; the plan's estimate was 3–5 hours together, stated as an
estimate); one meeting dropped (never adjudicated). No LLM pre-labeling. Splits: DEV for all
development, TEST once. **Table 1:** meetings, words, records, revisions (cross-meeting) per split
and corpus.

**4 Systems.** All three use the same model (gpt-6-luna, reasoning effort high) and the same label
definitions, so they differ only in how they read and represent commitments. (a) Direct: a whole
document (meeting or 4-meeting series) in one call. (b) Summarize-then-extract: a summary per
meeting, then the same extraction on summaries. (c) Tracker: 1000-word windows with 200 words of
context and the current records; the model proposes operations (create, revise, complete, cancel,
mark uncertain); code checks each one and stores every version in SQLite. **Fig. 2:** the three
systems side by side, with the tracker's propose → validate → version loop. Then, short:
*design trade-offs* (cost and latency vs. context length; what each system can and cannot
represent); *failure handling* (parse retry, invalid records kept, ungrounded evidence, API
retries, cost cap, freeze check); *security and privacy* (key only in `.env`, never committed;
only public transcripts leave the machine; no personal data beyond public meetings; annotators
not named in data files). Development on DEV, briefly: model choice and the midterm-prompt
ablation (the midterm's empty outputs came from the prompt and model, not from reading whole
meetings).

**5 Evaluation protocol.** Matching: `match` (evidence + action/object) and `match2` (owner +
action/object, calibrated on human data only), both reported because `match` penalizes systems
that quote summaries. Metrics: record P/R/F1, field accuracies and κ, revision links (incl.
cross-meeting), unsupported evidence, cost, latency. Protocol: settings frozen and checked in code
before TEST; TEST run once, 3 runs per system; paired bootstrap over meetings; **a difference is
claimed only if its 95% CI excludes 0 under both matchers** (fixed before TEST). Fairness: same
model and labels; the tracker uses more calls and cost, reported, not equalized.

**6 Results.** **Table 2:** TEST P/R/F1 under both matchers, link F1, cross-meeting link recall,
unsupported rate, cost and time per run (mean and range of 3 runs). **Fig. 3:** F1 with 95% CIs
per system and the three paired differences under both matchers (dot/forest plot). Verdicts:
direct ≫ summarize, tracker ≫ summarize, direct vs. tracker: no difference detected. Secondary
(labeled as such): the midterm's hypothesis that the tracker is better on fields and revisions is
not supported; the one difference (named owner) is a naming-convention artifact (post hoc check);
force: intention vs. firm commitment is the main confusion; evidence is real but incomplete;
completion ~45% end to end; same verdicts at thresholds 0.5–0.7; DEV → TEST drops (links,
force). **Fig. 4:** cost and latency vs. F1 (the trade-off, 9 runs).

**7 Error analysis.** **Fig. 5** (three panels): (a) miss rate by whether both, one or neither
annotator found the record in their first pass; (b) what the extra predictions are (near miss,
duplicate, contested, invented); (c) why gold revision links are missed (a version missed vs. not
linked). Text: two thirds of misses are records the annotators disagreed on; invented records are
almost absent (granularity, not hallucination); links fail because versions are missed; the long
series (21k words) is where direct reads less thoroughly. Two or three random examples (seed 0)
in the text or a small table.

**8 Limitations and discussion.** TEST is small (15 meetings; two AMI series hold 80% of the
records); one model; runs are not exactly repeatable (3 runs); the matchers are imperfect and were
not checked by people on system output; uncertainty labels unusable; secondary analyses partly
post hoc; scope changes (synthetic revision set and tracker component ablation dropped, with
reasons); MeetingBank's licenses disagree.

**9 Conclusion.** Two or three sentences.

**After the main body**
- *Code and Artifacts:* repo link; setup, `python demo/demo.py`, `python -m pytest`, reproduce
  commands (`src.compare_runs`, `src.test_analysis`, `src.error_analysis`); what is in `runs/`.
- *Contributions:* each member's part (**input needed from you**).
- *AI Use Statement:* what AI did (code, analysis, drafting, figures if PaperBanana is used) and
  what it did not (no gold labels); humans checked the paper.
- *Impact Statement:* short; public meetings, possible misuse (monitoring people's promises).
- *Appendix:* A. annotation rules and examples; B. prompts (excerpts) and the tracker's rules;
  C. full field accuracies, force confusion matrix, links by kind of change; D. DEV results and
  model selection; E. decision log (condensed); F. more error examples; G. license details.

## Figure plan

| Fig. | What | How it is made |
|---|---|---|
| 1 | One commitment through an AMI series: gold versions with quotes, each system's output | **side by side: PaperBanana vs. TikZ**; content from the gold and runs |
| 2 | System overview: three systems; the tracker's propose → validate → version loop | **side by side: PaperBanana vs. TikZ** |
| 3 | F1 with CIs, and paired differences, both matchers | matplotlib from `results/test/` (vector PDF) |
| 4 | Cost and time vs. F1, 9 runs | matplotlib from the runs' `usage.json` / `metrics.json` |
| 5 | Error analysis, 3 panels | matplotlib from `results/test/errors.json` |
| (appendix) | force confusion matrix; DEV vs. TEST | matplotlib |

Data plots are drawn from the result files only, never retyped numbers. PaperBanana makes raster
images with an image model, so its output is checked by hand for wrong labels or arrows before
use; whichever version is clearer goes in, and its use goes in the AI Use Statement.

## Decisions needed from you

1. **Author names:** the course paper needs names (use the template's `[accepted]` option so they
   show) and a Contributions section. The annotators are anonymous in our files; in the paper
   their names would appear as authors. OK?
2. **Contributions:** one line per member on what they did.
3. **Scope changes:** the rubric says to "agree on material scope changes before final
   evaluation". Dropped since the midterm: the synthetic revision set (real AMI revisions replace
   it) and the tracker component ablation. Was either agreed with the instructor? Either way the
   paper states them with the reason.
4. **Title**, if you prefer another.
