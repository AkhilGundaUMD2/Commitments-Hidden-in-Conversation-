# Notes for the final report

A running list of what the paper must say, with where the numbers and evidence live. Written by
hand as the work happens; newest decisions are dated. ★ = ask the annotators to confirm or
elaborate before it goes in the paper.

## Data and gold

- **24 meetings, 224 gold records.** `DenverCityCouncil_06152020_20-0488` was labeled by both
  annotators but never adjudicated, so it is excluded from the gold (it still counts in the
  agreement numbers). → `results/gold/report.md`, `config.yaml` (`excluded`).
- **Splits** (fixed Dec 8, `config.yaml`): DEV = 5 MeetingBank meetings + AMI series ES2010
  (9 meetings, 87 records, 18 revision links, 17 cross-meeting); TEST = 7 MeetingBank + ES2006 +
  ES2007 (15 meetings, 137 records). TEST is run once, after the freeze.
- **No LLM pre-labeling; only humans edit the gold.** `src/validate_gold.py` checks it, and
  `src/build_gold.py` builds `data/gold/gold.json`.
- ★ **Adjudication process:** the first passes differed because the rules did not cover enough
  cases. After comparing their labels, the annotators wrote rules for the cases they had not
  thought of, agreed on the rules together, then revised their labels to match.
  → `data/gold/README.md`, `results/gold/report.md`.
- ★ **MeetingBank owner convention** (decided Dec 8): in MeetingBank, "we should..." or "we need
  to..." with no named doer gets owner `unknown`, because "we" can mean the council, the city,
  staff or the public. In AMI "we" is always the project team, so it stays `Team`. The gold
  already followed this (0 `Team` owners in DEV MeetingBank gold, 26 `unknown`); the written rule
  in `data/gold/README.md` (rule 3) is to get a sub-bullet saying so (a human edit).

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
- **H5 (pending):** a human says yes/no, blind, on 119 borderline `match2` pairs from the final
  DEV runs of all three systems → `results/h5/` (worksheet, then `python -m src.h5 score`).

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

## Network and cost bookkeeping

- Every call's billed cost is logged (`usage.json`). One call failed mid-response on Dec 8
  (`IncompleteRead`); `src/model.py` now retries that too. A lost response may still be billed, so
  the OpenRouter key total can be slightly above the sum of the logs.
