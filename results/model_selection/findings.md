# Model choice (C1): findings and interpretation

Hand-written on Dec 8 2026 from the numbers in `report.md` (generated) and the run folders it
lists. All numbers are DEV (6 documents, 9 meetings, 87 gold records); TEST was not touched.
Model decision (H6): **luna-high, chosen by the team on Dec 8** (recommendation below).

**After the comparison** (`results/dev_final/prompt_choice.md`, `results/paper_notes.md`): the
`Team`/`unknown` issue below led to the final prompt `direct_v7`. Repeated luna-high runs also
showed that the single v5 run in this report (F1 0.762) was at the top of its spread: 4 runs
gave 0.700–0.762, mean 0.732. The other models' single runs have similar noise.

## Spend

| | USD |
|---|---|
| Comparison runs (section 1 + 3 of `report.md`) | 0.697 |
| Prompt development runs (section 0) + smoke test | 0.026 |
| `luna-high` + `direct_v3` run stopped part-way (no `usage.json`; from OpenRouter key total) | ~0.017 |
| **Total billed on the key so far (OpenRouter `/api/v1/key`)** | **0.739** |

## Main results (direct baseline, `direct_v5`, `match`)

| Model | F1 [95% CI] | P | R | Link F1 | Cost / DEV pass |
|---|---|---|---|---|---|
| `luna-high` (gpt-6-luna, effort high) | **0.762** [0.676, 0.870] | 0.734 | 0.793 | **0.73** | $0.028 |
| `terra-medium` (gpt-6.1-terra) | 0.741 [0.688, 0.809] | 0.686 | 0.805 | 0.60 | $0.202 |
| `luna-low` | 0.698 [0.614, 0.760] | 0.839 | 0.598 | 0.63 | $0.011 |
| `haiku-5.5` (claude-haiku-5.5, medium) | 0.672 [0.588, 0.771] | **0.920** | 0.529 | 0.67 | $0.020 |
| `sol-medium` (gpt-6.2-sol) | 0.508 [0.437, 0.618] | 0.356 | **0.885** | 0.32 | $0.421 |
| `gpt-4o-mini` (midterm model) | 0.231 [0.086, 0.436] | 0.706 | 0.138 | 0.00 | $0.008 |

The CIs of the top four overlap; with one run each and 9 meetings, their order is not reliable.
What is reliable: gpt-4o-mini is far behind, and sol is behind because of its precision.

## What each model does wrong (error analysis of `details.json`)

- **gpt-4o-mini:** returns almost nothing (17 predictions for 87 gold; 4 of 5 MeetingBank
  meetings empty) and 41% of what it returns has evidence that is not in the transcript
  (paraphrased or invented quotes). It never links revisions.
- **sol-medium (the largest model) over-extracts:** 216 predictions for 87 gold. 139 match no
  gold record, 108 of them AMI intentions/suggestions. It turns design ideas and descriptions
  of the agenda into commitments: "We can create a commercial..." (suggestion), "the detailed
  design, just more in-depth" (Team intention), "We were able to do it with that kind of chip"
  (Team intention). The annotators did not label these. **A bigger model is not better here:**
  the hard part of the task is the annotation boundary (what counts as a commitment), not
  reading comprehension.
- **haiku-5.5:** the most conservative: highest precision (0.92) and best owner accuracy
  (0.91; named owners 0.93), lowest recall of the strong models.
- **terra-medium:** high recall; in AMI it sometimes uses a first name the participants say
  ("Courtney", 6 pairs) where gold uses the role ("Marketing"). Highest `match2` F1 (0.709).
- **luna-high:** best F1, best revision links (12 of 18 found, all cross-meeting) and best
  status accuracy (0.97). Its weak spot is the owner (accuracy 0.65): 15 of its 24 owner
  errors are MeetingBank suggestions ("we should...", "we need to...") labeled `Team` where
  gold says `unknown`. This is also why its `match2` F1 (0.652, owner-weighted) is lower than
  its `match` F1. See "Owner of a council suggestion" below.

## Prompt ablation (professor's question about the midterm's empty outputs)

DEV MeetingBank only (5 meetings, 38 gold records), `match` F1:

| | midterm prompt (`direct_v2`) | final prompt (`direct_v5`) |
|---|---|---|
| **gpt-4o-mini** (midterm model) | 0.348 (8 pred, 3 of 5 meetings empty) | 0.190 (4 pred, 4 empty) |
| **luna-low** | 0.367 (11 pred, 1 empty) | **0.714** (32 pred, 0 empty) |

Changing only the prompt does not help gpt-4o-mini, and changing only the model barely helps
(0.35 → 0.37). Only both together fix it (0.71). **So the midterm's `[]` outputs came from both
causes together:** the midterm prompt told the model to skip requests nobody accepted, which are
most of the council's commitments (59% of MeetingBank gold records are suggestions), and
gpt-4o-mini stays near-empty even when told to label them.

## Prompt development (section 0 of `report.md`)

Two rounds of error analysis on DEV with `luna-low` (~$0.01 a run): F1 0.340 → 0.627 → 0.698;
revision-link F1 0 → 0.50 → 0.63.

- Round 1 (`direct_v4`): label suggestions even when nobody accepts them, and group plans
  (owner `Team`). A task reported done later is a new version with `revision_of`, not a
  `completed` field on the first record. In the v3 run the model folded the later
  "it's done" evidence into the first record, so link F1 was 0.
- Round 2 (`direct_v5`): in v4, all 20 matched AMI firm commitments (mostly tasks the Project
  Manager gave a role) were labeled `intention` (force accuracy 0.52 → 0.94 after the fix),
  and most decisions the team said it would make were missing.
- Scoring fix found at the same time: AMI records quote several meetings, so "evidence found in
  the transcript" is now checked against the whole document, not one meeting
  (`src/score.py`, `span_grounding`).

Caveat for the paper: the prompt was developed with `luna-low`, so the comparison may favor
the luna models a little.

## Owner of a council suggestion: guideline vs. practice ★

The written rule (`data/gold/README.md`, rule 3) says "if the task is for the whole group, put
`Team`". In practice the annotators never used `Team` in MeetingBank DEV gold (0 of 38 records;
26 are `unknown`): a council member's "we should..." gets `unknown`, and `Team` is used only in
AMI (24 of 49). The models read the written rule and put `Team`. ★ Ask the annotators to
confirm the convention ("in MeetingBank, a suggestion with no named doer has owner unknown").
The gold is not changed; if confirmed, the prompt can say it and the paper's guideline
description should say it. **Update Dec 8:** the team confirmed it for MeetingBank only (in AMI
"we" is always the project team, so `Team` stays); the final prompt `direct_v7` says so.

## Recommendation

**`luna-high`** for all three systems. It has the best F1 and revision links and costs about 1/7
of terra and 1/15 of sol. Its F1 is not reliably above terra's, but at equal quality the cost
decides, because the tracker makes many calls (~86 windows on DEV). It is slow (~4 min per DEV
pass, 30k reasoning tokens) but that is fine at this scale. Runner-up: `haiku-5.5` if precision
matters more than recall.

Expected cost with `luna-high` for the rest of the project (estimates, to be measured on DEV):
direct ≈ $0.03 per DEV pass and $0.05 per TEST pass; summarize-then-extract ≈ 2× that; tracker
≈ $0.1–0.3 per pass. Total for DEV tuning plus one TEST pass of all three systems: well under $2.

## Caveats to state in the paper

- One run per setting; reasoning models take no temperature, so reruns differ a little.
  (Cheap fix if wanted: 2 more `luna-high` DEV runs, ~$0.06, to report run-to-run spread.)
- DEV is small (9 meetings): CIs are ±0.05–0.10.
- The prompt was tuned on DEV with `luna-low` (see above).
- `match` relies on evidence quotes; `match2` (calibrated on human data only) does not. Under
  `match2`, terra is first (0.709) and luna-low, haiku and luna-high are tied (0.658, 0.657,
  0.652); luna-high loses its lead mainly because of the `Team`/`unknown` owner issue. gpt-4o-mini
  and sol are last under both matchers.
