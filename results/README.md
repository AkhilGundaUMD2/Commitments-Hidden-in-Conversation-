# Results

Numbers for the final report, one folder per analysis. Every folder is written by a script, so
it can be regenerated; nothing here is edited by hand. Raw system outputs stay in `runs/`.

| Folder | What | Made by | Status |
|---|---|---|---|
| `agreement/` | Inter-annotator agreement on the frozen first pass (tag `first-pass`), plus the adjudication worksheets | `python -m src.agreement` | done |
| `gold/` | Statistics of the adjudicated gold (`data/gold/gold.json`) for the paper's data section | `python -m src.build_gold` | done |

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
