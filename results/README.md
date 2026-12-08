# Results

Numbers for the final report, one folder per analysis. Every folder is written by a script, so
it can be regenerated; the only hand-written files are `paper_notes.md` and the `findings.md`
files. Raw system outputs stay in `runs/`.

**Start with `paper_notes.md`:** a running list of what the paper must say, with pointers to
the numbers below, and a **decision log** (every design and protocol choice, why it was made,
and what it costs) for the discussion and limitations sections. ★ marks items to confirm with
the annotators.

| Folder | What | Made by | Status |
|---|---|---|---|
| `agreement/` | Inter-annotator agreement on the frozen first pass (tag `first-pass`), plus the adjudication worksheets | `python -m src.agreement` | done |
| `gold/` | Statistics of the adjudicated gold (`data/gold/gold.json`) for the paper's data section | `python -m src.build_gold` | done |
| `match2_calibration/` | How `match2` (owner + action + object, no evidence) was set, on human data only; inter-annotator F1 under both matchers | `python -m src.calibrate_match2` | done |
| `model_selection/` | Model choice and midterm-vs-final prompt ablation (C1), baseline on DEV, with measured cost | `python -m src.model_selection` | done |
| `dev_final/` | After the model choice: final prompt (v5 vs. v6 vs. v7), tracker development, and the three final systems on DEV (3 runs each, paired bootstrap) | `python -m src.compare_runs results/dev_final/<spec>.json` | done |
| `freeze/` | Every setting and prompt fingerprint the TEST runs must use (frozen Dec 8) | `python -m src.freeze write` / `check` | frozen |
| `test/` | **The three systems on TEST**, run once after the freeze, 3 runs each, with the planned paired comparisons | `python -m src.compare_runs results/test/systems.json` | done |

## `agreement/`

| File | Contents |
|---|---|
| `report.md` | All tables, provenance, and notes for the paper. Start here |
| `metrics.json` | The same numbers, machine-readable (summary, per file, per meeting, annotator stats) |
| `per_file.csv`, `per_meeting.csv` | Agreement per annotation file and per meeting |
| `pairs.csv` | Every matched A–B pair with both values of every field (error analysis) |
| `unmatched.csv` | Records only one annotator has |
| `format_report.md` | Format problems in each annotator's files, to fix during adjudication |
| `worksheets/<file>.md` | One adjudication worksheet per MeetingBank meeting / AMI series |

**Metrics.**
- **Record level:** F1 = 2 × matched / (A + B), micro and macro, with 95% bootstrap CIs over
  meetings, coverage of each annotator, and sensitivity to the match threshold.
- **Matched pairs:** percent agreement and Cohen's κ for force, status, and uncertainty, with
  confusion matrices. Owner agreement (exact, relaxed, token F1, category κ); action, object,
  deadline, and condition agreement; evidence token overlap.
- **Revisions:** revision-link agreement, including links across meetings.
- **Descriptive statistics** of each annotator's labels (record counts and label distributions).

**Reproduce:** check out tag `first-pass`, then run `python -m src.agreement`. Output is
deterministic (seed 0). `report.md` records whether the annotation files matched the tag.

## `gold/`

| File | Contents |
|---|---|
| `report.md` | Dataset table (meetings, words, records, revisions per split and corpus), label distributions, gold vs. each first pass, per-file counts, notes for the paper |
| `stats.json` | The same numbers, plus provenance (commit, sha256 of `gold.json` and `gold_midterm.json`, splits) |

`gold.json` is built from `data/gold/adjudicated/` after the strict check in
`python -m src.validate_gold`; the splits and the one excluded meeting are in `config.yaml`.
Rebuilding gives the same output.

## `match2_calibration/`

`report.md` (chosen setting, grid, inter-annotator F1 under each matcher), `grid.csv`,
`metrics.json`. The reference is the evidence-based pairing of the two first passes; no system
output was used. Deterministic.

## `model_selection/`

`report.md` (generated: prompt development, model comparison, field results, prompt ablation,
cost), `findings.md` (hand-written: error analysis per model, the answer to the ablation
question, recommendation, caveats for the paper), `table.csv` (one row per run), `runs.json`
(the run folders in `runs/` behind every number, each marked `development` or `comparison`;
`python -m src.score <run>` recomputes them). Rebuild the report without API calls:
`python -m src.model_selection --report`. LLM runs are not exactly repeatable, so the run
folders are the record.

## `dev_final/`

Each table has a spec (`<name>.json`: the run folders, grouped, plus notes) and the generated
`<name>.md` / `<name>.csv`. Group rows give the mean and range over repeated runs.

| Table | Contents |
|---|---|
| `prompt_choice` | `direct_v5` (comparison prompt) vs. `v6` vs. `v7` (final), luna-high, 1-4 runs each, and the decision |
| `tracker_choice` | Tracker prompt `v1`-`v4` and window size (400 vs. 1000 words), and the decision (`v4`, 1000) |
| `systems` | **The three final systems on DEV**, 3 runs each, with paired bootstrap over meetings |

## `test/`

`systems.json` (the 9 TEST run folders, grouped by system, the planned comparisons and notes),
`systems.md` / `systems.csv` (generated: one row per run, mean and range per system, paired
bootstrap over meetings under both matchers). The analysis plan and decision rule were fixed
before TEST (`paper_notes.md`, decision log #19); the results and verdicts are summarized in
`paper_notes.md`. TEST is not re-run.

`analysis.md` / `analysis.json` (`python -m src.test_analysis`, offline): the secondary analyses
the midterm promised plus robustness checks: each system's F1 with a CI, every field accuracy
and κ, the force confusion matrix, completion, revisions by kind of change, evidence P/R/F1,
the midterm's hypothesis-(i) tests on like-for-like records, threshold sensitivity, and DEV vs.
TEST for every metric. Every run is re-scored in memory and reproduces its `metrics.json`; at
the frozen thresholds the comparisons equal `systems.md` exactly.

`errors.md` / `errors.json` (`python -m src.error_analysis`, offline): the error analysis.
Missed and extra records by category, split by whether the annotators' first passes agreed on
the record (genuine ambiguity vs. extraction failure); owner, status and revision-link errors;
a check of the AMI owner naming convention (participants' names vs. roles, post hoc); recall by
document length; and random examples (seed 0) of each kind of error.

## `freeze/`

`freeze.json` (machine-readable) and `freeze.md`: model and its settings, each system's prompt
and prompt fingerprint (sha256 of the exact prompt text), tracker window settings, scoring
thresholds, the gold file's sha256, and the TEST meetings. The frozen code is the commit that
adds these files. `python -m src.freeze check runs/<run>` fails if a run differs in any of them.
