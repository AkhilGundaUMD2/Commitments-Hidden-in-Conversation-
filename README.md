# Commitments Hidden in Conversation

## Layout
```
src/           pipeline code (load, prompt, model, parse, match, metrics, run)
data/
  meetingbank/ transcripts.json (pipeline), transcripts_txt/ (annotators), legacy_plain.json
  ami/         same layout plus raw/ QMSum files and series.json
  gold/        gold.json (scored), annotations/annotator_{a,b}/, adjudicated/; see data/gold/README.md
runs/          one folder per run (metrics, details, raw model output)
results/       numbers for the final report, one folder per analysis; see results/README.md
annotation/    annotation guide
reports/       proposal/, midterm/, final/ (ICML), shared references.bib
config.yaml    model, data and threshold settings
```

## Setup
```
py -3.11 -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```
Put the API key in `.env` (git-ignored), e.g. `OPENAI_API_KEY=...`.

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

## Run
```
python -m src.run --config config.yaml --mock   # smoke test; no API calls
python -m src.run --config config.yaml          # real run on DEV (the default split)
python -m src.run --config config.yaml --limit 2
python -m src.run --config config.yaml --split test   # once, after the freeze
```
Mock mode with the bundled sample transcript: set `transcripts_path: data/sample_transcripts.json`.

## Outputs (`runs/<model>_<timestamp>/`)
- `metrics.json`: aggregate metrics
- `per_meeting.json`: counts per meeting
- `details.json`: every prediction, grounding score, match, and field result (use for error analysis)
- `raw/`: raw model responses
- `config.json`: config and prompt version used

## Metrics
- Commitment precision / recall / F1 (one-to-one matching on evidence + action/object similarity)
- Field accuracy on matched pairs: force, status, uncertainty (exact); action, object, condition, deadline (fuzzy); owner (set F1)
- Unsupported rate: predictions whose evidence is not found in the transcript
- Parse failures and invalid records

## Changing models
Edit `model` in `config.yaml`. Any LiteLLM model string works.
