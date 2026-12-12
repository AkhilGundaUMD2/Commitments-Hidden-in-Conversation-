# Commitments Hidden in Conversation

## Layout
```
src/           pipeline code (load, prompt, model, parse, match, match2, metrics, run, score,
               tracker)
               plus gold tools (agreement, validate_gold, build_gold) and experiments
               (calibrate_match2, model_selection, compare_runs, freeze, test_analysis,
               error_analysis)
data/
  meetingbank/ transcripts.json (pipeline), transcripts_txt/ (annotators), legacy_plain.json
  ami/         same layout plus raw/ QMSum files and series.json
  gold/        gold.json (scored), annotations/annotator_{a,b}/, adjudicated/,
               Annotation_Guide.pdf (label definitions; the rules in data/gold/README.md override it)
runs/          one folder per run (metrics, details, raw model output)
tests/         automated tests (python -m pytest)
demo/          repeatable demo (python demo/demo.py)
results/       numbers for the final report, one folder per analysis; see results/README.md
reports/       proposal/, midterm/, final/ (ICML); each report has its own references.bib
config.yaml    model, data and threshold settings
```

## Setup
```
py -3.11 -m venv .venv          # macOS/Linux: python3.11 -m venv .venv 
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```
Put the API key in `.env` (git-ignored): `OPENROUTER_API_KEY=...`. Only new model runs (and
`demo.py --live`) need it; the tests, the offline demo and re-scoring the saved runs do not.

## Data
MeetingBank transcripts come from `lytang/MeetingBank-transcript` on Hugging Face. It has
speaker-labeled turns (`Speaker 3: ...`), but the IDs are anonymous diarization labels, not names.
The first run downloads the CSVs and caches the needed meetings in
`data/meetingbank/transcripts.json`. Runs before December 2026 used the plain-text
`huuuyeah/meetingbank` release (`data/meetingbank/legacy_plain.json`); see the comment in
`config.yaml`. Readable copies for annotators: `python -m src.export_transcripts <ids>` writes
`data/meetingbank/transcripts_txt/`.

AMI meetings (series ES2006, ES2007, ES2010, meetings a–d) come from QMSum and live in
`data/ami/` (see `data/ami/README.md`). Build them with `python -m src.ami`. Speakers are roles
(Project Manager, Marketing, User Interface, Industrial Designer). The loader picks AMI IDs
like `ES2006a` up automatically.

Gold: humans write `data/gold/adjudicated/`; `python -m src.validate_gold` checks it strictly and
`python -m src.build_gold` builds `data/gold/gold.json` (statistics in `results/gold/`). DEV and
TEST meetings are listed under `splits` in `config.yaml`.

## Demo (no API key needed)
```
python demo/demo.py          # about 20 s; same output every time
python demo/demo.py --live   # also runs the real model on one short DEV meeting (needs the key; < $0.01)
```
1. **Tracker walkthrough:** the real tracker code on a short two-meeting conversation written for
   the demo, with a scripted model that proposes fixed operations, some of them bad. It prints
   every operation, accepted or rejected with the reason, and the version history stored in
   SQLite (a deadline change, a completion, a conditional promise made firm, a cancellation).
2. **Whole pipeline, mock model,** for each system on one DEV meeting: load, prompt, parse,
   place, score, write a run folder.
3. **TEST results reproduced:** all 9 saved TEST runs re-scored and compared with the reported
   numbers.

Output goes to `demo/output/` (git-ignored).

## Tests
```
python -m pytest                  # all 94 tests, about 25 s
python -m pytest -m "not slow"    # unit tests only, about 5 s
```
No API key or network: the model and the HTTP calls are replaced by fakes. What they cover:
- `test_schema_parse.py`: the record schema; finding the JSON in model output; invalid records kept
  apart with their error.
- `test_matching_metrics.py`: grounding, both matchers (one-to-one, threshold, `match2` fair to
  paraphrased evidence, owner weight), κ, P/R/F1, owner matching and categories.
- `test_tracker.py`: the rules the tracker enforces (12 kinds of rejected operation), versions
  never overwritten, window splitting, retry then skip on unparseable output.
- `test_pipeline_failures.py`: retry on unparseable output, placing a record in the meeting its
  evidence comes from, API retries and failures, the cost cap, a missing key.
- `test_scoring.py`: per-meeting matching, revision links across meetings, unsupported evidence.
- `test_gold_and_results.py`: the gold validates and is the frozen one; splits; every TEST run
  passes the freeze check; re-scoring each saved TEST run gives exactly its reported numbers; the
  TEST table (`results/test/systems.csv`) comes from the runs.
- `test_end_to_end.py`: `python -m src.run --mock` for each system on one DEV meeting.

## How the system handles failures
- **Model output is not JSON:** one retry with a repair message; if it fails again, that unit is
  recorded as a parse failure (direct and summarize: the document gets no records; tracker: the
  window is skipped and logged) and the run goes on. Raw outputs are kept in `raw/`.
- **A record fails the schema:** kept in `predictions.json` under `invalid` with the error, not
  dropped silently.
- **Evidence not in the transcript:** counted as unsupported (reported metric). The tracker rejects
  such an operation outright.
- **Wrong or missing meeting ID:** the record is placed in the meeting where its evidence is found.
- **Tracker operations:** the model only proposes; code rejects, with a logged reason, unknown
  operations, missing or ungrounded evidence, evidence outside the new lines, unknown or cancelled
  targets, changes that change nothing, and a model setting "revised" itself. Every version is
  kept (`<run>/tracker/<doc>.sqlite`), never overwritten.
- **API errors:** rate limits, server errors, timeouts and dropped connections are tried up to 5
  times in all (waits of 5, 10, 20, 40 s between tries); other errors stop with the provider's message. A missing key
  fails at start-up.
- **Output cut off** at `max_tokens`: logged as a warning; `usage.json` keeps each call's finish
  reason.
- **Cost:** `--max-cost` stops the run before the next call once spending passes the cap; what
  was done is scored and the run is marked incomplete.
- **Wrong settings on TEST:** `python -m src.freeze check` fails if a setting, prompt fingerprint,
  the gold, or the code commit differs from the freeze.

## Run
Activate this project's venv first (`.venv\Scripts\activate`); another project's `python` will
miss packages.
```
python -m src.run --mock                          # smoke test; no API calls
python -m src.run --preset luna-low               # baseline on DEV (default split)
python -m src.run --preset luna-low --docs ES2010 # only some documents
python -m src.run --preset gpt-4o-mini --prompt direct_v2 --corpus meetingbank
python -m src.run --preset luna-low --max-cost 0.20   # stop once the run costs more than $0.20
python -m src.run --preset luna-low --system summarize   # summarize-then-extract
python -m src.run --preset luna-low --system tracker     # structured incremental tracker
python -m src.run --preset luna-low --split test  # once, after the freeze
python -m src.score runs/<run>                    # re-score a run (no API calls)
```
**Systems** (all share the label definitions of the final prompt):
- `direct` (default): one call per document returns the records.
- `summarize`: a free-form summary per meeting, then the extraction prompt on the summaries only.
  Its evidence quotes the summary, so `match2` is the fair matcher for it.
- `tracker`: reads the transcript a window of lines at a time (`tracker_window_words`, 1000 in
  `config.yaml`, plus `tracker_context_words`, 200, of earlier lines) with the current records; the model
  proposes operations (create, revise, complete, cancel, mark_uncertain), code validates them
  (schema, evidence in the new lines, target exists, real change) and stores every version in
  SQLite (`<run>/tracker/<doc>.sqlite`, with every operation and the reason for each
  rejection). Options: `--tracker-prompt tracker_v3`, `--window-words 1000`, `--context-words 200`
  (or the same keys in `config.yaml`).

Before TEST: `python -m src.freeze write` records every setting and prompt fingerprint
(`results/freeze/`); `python -m src.freeze check runs/<run>` confirms a run used them (and, for TEST runs, that the
git commit the run recorded has the frozen `src/`, `config.yaml` and gold).

A **document** is one MeetingBank meeting or one whole AMI series (4 meetings), read in one go so
revisions can cross meetings. Prompts (`src/prompt.py`): `direct_v7` (final; tracker:
`tracker_v4`), `direct_v5` (used for the model comparison), `direct_v2` (midterm, one meeting
at a time), `direct_v3`/`v4`/`v6` (DEV development steps; see `results/paper_notes.md`). The
default model is gpt-6-luna with reasoning effort high (`config.yaml`), so `python -m src.run`
needs no `--preset`. Mock mode with the bundled sample transcript: set
`transcripts_path: data/sample_transcripts.json`.

Compare groups of runs (e.g. repeated runs, mean and range):
`python -m src.compare_runs results/dev_final/prompt_choice.json` (spec format in the script).

## Outputs (`runs/<name>_<prompt>_<split>_<timestamp>/`)
- `config.json`: settings, prompt version, OpenRouter prices at run time
- `raw/`: raw model responses, one file per call
- `predictions.json`: parsed records per document, parse failures, invalid records
- `usage.json`: every API call with tokens, reasoning tokens, billed cost (USD) and seconds
- `metrics.json`: all metrics, both matchers, overall and per corpus
- `per_doc.json`: counts per document and meeting
- `details.json`: every prediction, grounding score, pair and field result (error analysis)
- `borderline_match2.csv`: `match2` pairs near the threshold (error analysis)

## Metrics (`src/score.py`)
- Record precision / recall / F1, micro over meetings, with 95% bootstrap CIs over meetings, under
  two matchers: `match` (evidence + action/object) and `match2` (owner + action + object, no
  evidence; calibrated on human data in `results/match2_calibration/`)
- Matched pairs: force, status, uncertainty (accuracy and Cohen's κ vs. gold); action, object,
  deadline, condition (fuzzy); owner (token F1 and relaxed match); named-owner accuracy;
  F1 of the `completed` and `revised` status classes; uncertainty-true F1
- Revisions: link precision / recall / F1 and cross-meeting link recall
- Unsupported rate (evidence not found in the transcript), parse failures, invalid records
- Cost, tokens and time per run

## Changing models
Model settings live in `config.yaml`: either `model` (OpenRouter `openrouter/<id>`, called
directly; any other LiteLLM model string also works) or a named preset under `model_presets`
(`--preset`). The OpenRouter key goes in `.env` as `OPENROUTER_API_KEY`.
