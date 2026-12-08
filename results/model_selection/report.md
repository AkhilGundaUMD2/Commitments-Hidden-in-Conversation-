# Model choice and prompt ablation (C1)

Made by `python -m src.model_selection`; do not edit by hand. Per-run outputs are in the run folders listed in `runs.json`; every number below can be recomputed with `python -m src.score <run>`.

## Setup

- **System:** direct-prompting baseline (`src/run.py`): one call per document. A document is one MeetingBank meeting or one whole AMI series (four meetings under `=== Meeting <ID> ===` headers), so revisions can cross meetings. Predictions are put in the meeting where their evidence is found.
- **Data:** DEV split (`config.yaml`): 5 MeetingBank meetings + AMI series ES2010 = 6 documents, 9 meetings, 87 gold records, 18 gold revision links (17 cross-meeting). TEST was not touched.
- **Prompts:** `direct_v5` = the prompt frozen for this comparison, developed on DEV (section 0); the final prompt adds one owner convention found here (`results/paper_notes.md`). `direct_v2` = midterm prompt, unchanged, reading one meeting at a time. All versions are in `src/prompt.py`; each run's `config.json` records a fingerprint (`prompt_sha256`) of the exact text.
- **Models:** OpenRouter presets in `config.yaml` (`model_presets`). Reasoning models get no temperature (they do not accept one); gpt-4o-mini runs at temperature 0. Seed 0 where supported. One run per setting, so small differences are noise.
- **Scoring:** `src/score.py`. `match` = evidence + action/object (threshold 0.6); `match2` = owner + action + object, no evidence (threshold 0.6, owner weight 0.2; calibrated on human data, `results/match2_calibration/`). 95% CIs: bootstrap over meetings (1000 resamples, seed 0).
- **Cost:** OpenRouter's billed cost per call (`usage.json` in each run). Comparison runs: **$0.697**; with prompt development: **$0.722** (budget $1.50).

## 0. Prompt development (DEV, before the comparison)

The prompt was developed on DEV only, by reading the errors of cheap runs (mostly `luna-low`), in two rounds. Each round fixed a pattern seen across many records, not single cases. The prompt was then frozen for the comparison below. Because it was tuned with `luna-low`, the comparison may slightly favor that model.

| Preset | Prompt | Change | Pred | P | R | F1 | F1 MB | F1 AMI | Force acc | Status acc | Link F1 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `luna-low` | direct_v3 | first draft: v2 + adjudication rules + multi-meeting documents | 19 | 0.947 | 0.207 | **0.340** | 0.273 | 0.387 | 0.94 | 0.33 | 0.00 | $0.007 |
| `luna-low` | direct_v4 | round 1: label unaccepted suggestions and group plans; a status change reported later is a new version | 47 | 0.894 | 0.483 | **0.627** | 0.698 | 0.563 | 0.52 | 0.98 | 0.50 | $0.010 |
| `gpt-4o-mini` | direct_v3 | first draft: v2 + adjudication rules + multi-meeting documents | 14 | 0.714 | 0.115 | **0.198** | 0.190 | 0.203 | 0.90 | 0.50 | 0.00 | $0.008 |
| `luna-low` | direct_v5 | round 2: Project Manager assignments are firm commitments; record each decision the team says it will make | 62 | 0.839 | 0.598 | **0.698** | 0.714 | 0.684 | 0.94 | 0.92 | 0.63 | $0.011 |

Development runs whose scores differ from what was printed at run time were re-scored with the final scorer (`python -m src.score`), so all rows use the same metrics. A `luna-high` run with `direct_v3` was stopped part-way when the prompt problems were found; it is not used.

## 1. Model choice (direct_v5, all DEV)

| Preset | Model | Effort | Cost | Tokens in / out (reasoning) | Seconds | Pred | P | R | F1 [95% CI] | F1 match2 | F1 MB | F1 AMI | Link F1 | Unsupported |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `luna-low` | openai/gpt-6-luna | low | $0.011 | 47,874 / 12,454 (2,284) | 62 | 62 | 0.839 | 0.598 | **0.698** [0.614, 0.76] | 0.658 | 0.714 | 0.684 | 0.63 | 0.02 |  |
| `gpt-4o-mini` | openai/gpt-4o-mini | – | $0.008 | 47,880 / 2,482 (0) | 37 | 17 | 0.706 | 0.138 | **0.231** [0.086, 0.436] | 0.135 | 0.190 | 0.258 | 0.00 | 0.41 |  |
| `luna-high` | openai/gpt-6-luna | high | $0.028 | 47,874 / 45,971 (30,348) | 243 | 94 | 0.734 | 0.793 | **0.762** [0.676, 0.87] | 0.652 | 0.682 | 0.833 | 0.73 | 0.03 |  |
| `haiku-5.5` | anthropic/claude-haiku-5.5 | medium | $0.020 | 73,063 / 26,102 (15,306) | 101 | 50 | 0.920 | 0.529 | **0.672** [0.588, 0.771] | 0.657 | 0.677 | 0.667 | 0.67 | 0.02 |  |
| `terra-medium` | openai/gpt-6.1-terra | medium | $0.202 | 82,302 / 27,718 (2,632) | 361 | 102 | 0.686 | 0.805 | **0.741** [0.688, 0.809] | 0.709 | 0.720 | 0.754 | 0.60 | 0.00 |  |
| `sol-medium` | openai/gpt-6.2-sol | medium | $0.421 | 47,874 / 32,366 (1,577) | 362 | 216 | 0.356 | 0.885 | **0.508** [0.437, 0.618] | 0.462 | 0.639 | 0.447 | 0.32 | 0.00 |  |

P / R / F1 use `match`. Gold: 87 records (38 MeetingBank, 49 AMI). Unsupported = predictions whose evidence is not found in the transcript.

## 2. Fields on matched pairs (match)

| Preset | Force acc | Force κ | Status acc | Status κ | Completed F1 | Revised F1 | Uncert. acc | Owner acc | Named-owner acc | Action | Object | Deadline | Links found | Cross-meeting found | Links predicted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `luna-low` | 0.94 | 0.91 | 0.92 | 0.90 | 0.86 | 0.88 | 0.94 | 0.94 | 0.89 (n=27) | 0.35 | 0.83 | 0.65 | 10/18 | 10/17 | 14 |
| `gpt-4o-mini` | 0.83 | 0.00 | 0.50 | 0.00 | 0.00 | 0.00 | 0.92 | 0.50 | 0.60 (n=10) | 0.50 | 0.58 | 0.92 | 0/18 | 0/17 | 0 |
| `luna-high` | 0.91 | 0.87 | 0.97 | 0.96 | 0.97 | 0.97 | 0.96 | 0.65 | 0.83 (n=30) | 0.57 | 0.80 | 0.43 | 12/18 | 12/17 | 15 |
| `haiku-5.5` | 0.91 | 0.85 | 0.91 | 0.88 | 0.95 | 0.90 | 0.89 | 0.91 | 0.93 (n=28) | 0.54 | 0.83 | 0.48 | 9/18 | 9/17 | 9 |
| `terra-medium` | 0.89 | 0.83 | 0.84 | 0.79 | 0.85 | 0.81 | 0.96 | 0.74 | 0.65 (n=31) | 0.61 | 0.79 | 0.66 | 13/18 | 13/17 | 25 |
| `sol-medium` | 0.91 | 0.86 | 0.90 | 0.86 | 0.85 | 0.85 | 0.95 | 0.69 | 0.85 (n=33) | 0.55 | 0.78 | 0.65 | 12/18 | 12/17 | 57 |

Owner acc ignores case, punctuation and titles. Named-owner acc counts only pairs whose gold owner is a named person, role or body (not `unknown` or `Team`). κ is Cohen's kappa between system and gold labels on matched pairs (human-human κ on the first pass: force 0.70, status 0.72).

## 3. Prompt ablation: midterm vs. final prompt (DEV MeetingBank, 5 meetings, 38 gold records)

Professor's question: were the midterm's empty (`[]`) outputs due to a weak model or to the prompt?

| Model | Prompt | Pred | Gold | Empty meetings | P | R | F1 | F1 match2 |
|---|---|---|---|---|---|---|---|---|
| `gpt-4o-mini` | direct_v2 | 8 | 38 | 3 | 1.000 | 0.211 | 0.348 | 0.130 |
| `gpt-4o-mini` | direct_v5 | 4 | 38 | 4 | 1.000 | 0.105 | 0.190 | 0.048 |
| `luna-low` | direct_v2 | 11 | 38 | 1 | 0.818 | 0.237 | 0.367 | 0.204 |
| `luna-low` | direct_v5 | 32 | 38 | 0 | 0.781 | 0.658 | 0.714 | 0.629 |

`direct_v5` rows are the MeetingBank part of the section-1 runs. Empty meetings = meetings with no predicted records (2 of the 5 meetings have only 1 gold record).

## 4. Cost of the baseline

| Preset | One DEV pass | One TEST pass (scaled by words) | Per 1k transcript words |
|---|---|---|---|
| `luna-low` | $0.011 | $0.020 | $0.00043 |
| `gpt-4o-mini` | $0.008 | $0.015 | $0.00031 |
| `luna-high` | $0.028 | $0.051 | $0.00108 |
| `haiku-5.5` | $0.020 | $0.037 | $0.00079 |
| `terra-medium` | $0.202 | $0.367 | $0.00782 |
| `sol-medium` | $0.421 | $0.767 | $0.01631 |

DEV has 25,798 transcript words and TEST 47,003 (`results/gold/report.md`). The tracker reads the transcript in windows and makes many calls, so it will cost several times the baseline; summarize-then-extract about twice.

## Notes

- One run per setting on a small DEV set (9 meetings), so the CIs are wide; treat differences of a few points as noise.
- Runs with reasoning models are not exactly repeatable (no temperature), which the paper should say.
- TEST stays untouched until the freeze.
