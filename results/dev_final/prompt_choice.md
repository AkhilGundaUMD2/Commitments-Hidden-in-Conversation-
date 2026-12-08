# Final prompt choice on DEV: direct_v5 vs. v6 vs. v7 (luna-high, repeated runs)

Made by `python -m src.compare_runs results/dev_final/prompt_choice.json` from the scored run folders; do not edit by hand. Group rows: mean (min–max) over the runs.

| Group | Run | Pred | P | R | F1 | F1 match2 | F1 MB | F1 AMI | Link F1 | Owner acc | Owner acc MB | Force acc | Status acc | Unsupported | Cost $ | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct_v5 (all DEV) | `luna-high_direct_v5_dev_20261208_025333` | 94 | 0.734 | 0.793 | 0.762 | 0.652 | 0.682 | 0.833 | 0.73 | 0.65 | 0.28 | 0.91 | 0.97 | 0.03 | 0.028 | 243 |
| direct_v5 (all DEV) | `luna-high-r1_direct_v5_dev_20261208_035753` | 87 | 0.747 | 0.747 | 0.747 | 0.701 | 0.693 | 0.788 | 0.59 | 0.57 | 0.27 | 0.88 | 0.94 | 0.03 | 0.027 | 296 |
| direct_v5 (all DEV) | `luna-high-r2_direct_v5_dev_20261208_035753` | 100 | 0.670 | 0.770 | 0.717 | 0.663 | 0.675 | 0.748 | 0.62 | 0.72 | 0.33 | 0.94 | 0.97 | 0.02 | 0.032 | 344 |
| direct_v5 (all DEV) | `luna-high-r3_direct_v5_dev_20261208_035753` | 93 | 0.677 | 0.724 | 0.700 | 0.633 | 0.706 | 0.695 | 0.65 | 0.49 | 0.17 | 0.92 | 0.94 | 0.03 | 0.027 | 294 |
| **direct_v5 (all DEV)** | mean of 4 | **94** (87–100) | **0.707** (0.670–0.747) | **0.759** (0.724–0.793) | **0.732** (0.700–0.762) | **0.662** (0.633–0.701) | **0.689** (0.675–0.706) | **0.766** (0.695–0.833) | **0.65** (0.59–0.73) | **0.61** (0.49–0.72) | **0.26** (0.17–0.33) | **0.91** (0.88–0.94) | **0.95** (0.94–0.97) | **0.03** (0.02–0.03) | 0.028 | **294** (243–344) |
| direct_v6 (all DEV) | `luna-high_direct_v6_dev_20261208_034018` | 98 | 0.633 | 0.713 | 0.670 | 0.627 | 0.675 | 0.667 | 0.65 | 0.92 | 0.86 | 0.90 | 0.94 | 0.00 | 0.028 | 307 |
| direct_v7 (all DEV) | `luna-high-r1_direct_v7_dev_20261208_035155` | 103 | 0.621 | 0.736 | 0.674 | 0.632 | 0.598 | 0.738 | 0.60 | 0.91 | 0.85 | 0.86 | 0.88 | 0.02 | 0.029 | 285 |
| direct_v7 (all DEV) | `luna-high-r2_direct_v7_dev_20261208_035155` | 99 | 0.646 | 0.736 | 0.688 | 0.645 | 0.629 | 0.742 | 0.65 | 0.83 | 0.75 | 0.91 | 0.92 | 0.05 | 0.029 | 312 |
| direct_v7 (all DEV) | `luna-high-r3_direct_v7_dev_20261208_035155` | 76 | 0.750 | 0.655 | 0.699 | 0.699 | 0.693 | 0.705 | 0.56 | 0.93 | 0.88 | 0.93 | 0.95 | 0.01 | 0.025 | 252 |
| **direct_v7 (all DEV)** | mean of 3 | **93** (76–103) | **0.673** (0.621–0.750) | **0.709** (0.655–0.736) | **0.687** (0.674–0.699) | **0.659** (0.632–0.699) | **0.640** (0.598–0.693) | **0.728** (0.705–0.742) | **0.60** (0.56–0.65) | **0.89** (0.83–0.93) | **0.83** (0.75–0.88) | **0.90** (0.86–0.93) | **0.91** (0.88–0.95) | **0.03** (0.01–0.05) | 0.028 | **283** (252–312) |
| direct_v5 (ES2010 only) | `luna-high-rep1_direct_v5_dev_20261208_034618` | 54 | 0.741 | 0.816 | 0.777 | 0.777 | – | 0.777 | 0.71 | 0.80 | – | 0.90 | 0.85 | 0.02 | 0.027 | 252 |
| direct_v5 (ES2010 only) | `luna-high-rep2_direct_v5_dev_20261208_034618` | 58 | 0.690 | 0.816 | 0.748 | 0.729 | – | 0.748 | 0.62 | 0.95 | – | 0.93 | 0.88 | 0.02 | 0.015 | 156 |
| **direct_v5 (ES2010 only)** | mean of 2 | **56** (54–58) | **0.715** (0.690–0.741) | **0.816** (0.816–0.816) | **0.762** (0.748–0.777) | **0.753** (0.729–0.777) | – | **0.762** (0.748–0.777) | **0.66** (0.62–0.71) | **0.88** (0.80–0.95) | – | **0.91** (0.90–0.93) | **0.86** (0.85–0.88) | **0.02** (0.02–0.02) | 0.021 | **204** (156–252) |
| direct_v6 (ES2010 only) | `luna-high-rep1_direct_v6_dev_20261208_034618` | 52 | 0.692 | 0.735 | 0.713 | 0.693 | – | 0.713 | 0.58 | 1.00 | – | 0.92 | 0.83 | 0.00 | 0.009 | 103 |
| direct_v6 (ES2010 only) | `luna-high-rep2_direct_v6_dev_20261208_034618` | 45 | 0.756 | 0.694 | 0.723 | 0.723 | – | 0.723 | 0.65 | 0.94 | – | 0.88 | 0.94 | 0.02 | 0.010 | 121 |
| **direct_v6 (ES2010 only)** | mean of 2 | **48** (45–52) | **0.724** (0.692–0.756) | **0.714** (0.694–0.735) | **0.718** (0.713–0.723) | **0.708** (0.693–0.723) | – | **0.718** (0.713–0.723) | **0.61** (0.58–0.65) | **0.97** (0.94–1.00) | – | **0.90** (0.88–0.92) | **0.89** (0.83–0.94) | **0.01** (0.00–0.02) | 0.010 | **112** (103–121) |

P / R / F1 use `match` (evidence + action/object); `F1 match2` uses owner + action + object. Owner acc ignores case, punctuation and titles. Unsupported = predictions whose evidence is not found in the document.

## Paired bootstrap over meetings (A − B)

| A | B | Matcher | F1 A | F1 B | A − B | 95% CI | p (two-sided) | Meetings |
|---|---|---|---|---|---|---|---|---|
| direct_v5 (all DEV) | direct_v7 (all DEV) | `match` | 0.731 | 0.686 | **+0.045** | [+0.005, +0.074] | 0.0310 | 9 |
| direct_v5 (all DEV) | direct_v7 (all DEV) | `match2` | 0.662 | 0.657 | **+0.005** | [-0.050, +0.040] | 0.7728 | 9 |

10,000 resamples of meetings, seed 0. Repeated runs of a system are pooled per meeting (counts summed), so F1 here is the micro F1 over all its runs. p = twice the share of resamples on the other side of zero.

## Notes

- All runs: gpt-6-luna, reasoning effort high, DEV split, Dec 8 2026. Identical settings give different outputs (reasoning models take no temperature), so each prompt was run several times.
- direct_v5 = prompt of the model comparison. v6 and v7 add the MeetingBank owner convention (a council 'we should...' with no named doer has owner unknown, not Team): v6 by rewording the two Team lines, v7 as one added bullet with the AMI text unchanged. Exact texts: src/prompt.py.
- 'ES2010 only' runs cover just the AMI document (one call each); their MeetingBank columns are empty.
- The first direct_v6 attempt failed on a dropped connection (IncompleteRead) before ES2010 and is not used; src/model.py now retries that error.
- Decision (Dec 8): direct_v7 is the final prompt. Owner accuracy on MeetingBank rises from 0.26 (v5) to 0.83 and match2 F1 is unchanged (0.662 vs. 0.659); match F1 drops from 0.732 to 0.687 on average (every v5 run is above every v7 run, but only by 0.001 at the closest). The prompt should state the labeling convention the team uses, so the small extraction cost is accepted and reported.
- Run-to-run spread with identical settings is large: DEV F1 0.700-0.762 over 4 v5 runs; ES2010 F1 0.695-0.833 over 6 v5 runs. Differences of a few points between single runs are noise.
