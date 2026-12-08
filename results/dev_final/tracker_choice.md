# Tracker development on DEV (luna-high): prompt version and window size

Made by `python -m src.compare_runs results/dev_final/tracker_choice.json` from the scored run folders; do not edit by hand. Group rows: mean (min–max) over the runs.

| Group | Run | Pred | P | R | F1 | F1 match2 | F1 MB | F1 AMI | Link F1 | Owner acc | Owner acc MB | Force acc | Status acc | Unsupported | Cost $ | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tracker_v1, 400 (King County only) | `trackertest-luna-high_tracker_v1_dev_20261208_033643` | 45 | 0.422 | 0.950 | 0.585 | 0.523 | 0.585 | – | 0.00 | 0.84 | 0.84 | 0.95 | 0.95 | 0.00 | 0.019 | 183 |
| tracker_v2, 400 (King County only) | `trackertest-luna-high_tracker_v2_dev_20261208_035856` | 24 | 0.667 | 0.800 | 0.727 | 0.545 | 0.727 | – | 0.00 | 0.88 | 0.88 | 0.94 | 0.94 | 0.00 | 0.013 | 162 |
| tracker_v2, 400 (all DEV) | `luna-high_tracker_v2_dev_20261208_040435` | 189 | 0.376 | 0.816 | 0.514 | 0.435 | 0.659 | 0.447 | 0.20 | 0.82 | 0.76 | 0.85 | 0.65 | 0.00 | 0.105 | 1208 |
| tracker_v2, 400 (all DEV) | `luna-high-r2_tracker_v2_dev_20261208_041136` | 190 | 0.347 | 0.759 | 0.477 | 0.397 | 0.628 | 0.408 | 0.11 | 0.82 | 0.78 | 0.79 | 0.58 | 0.00 | 0.103 | 1189 |
| tracker_v2, 400 (all DEV) | `luna-high-r3_tracker_v2_dev_20261208_041136` | 169 | 0.414 | 0.805 | 0.547 | 0.477 | 0.667 | 0.491 | 0.26 | 0.77 | 0.81 | 0.84 | 0.64 | 0.00 | 0.098 | 1141 |
| **tracker_v2, 400 (all DEV)** | mean of 3 | **183** (169–190) | **0.379** (0.347–0.414) | **0.793** (0.759–0.816) | **0.513** (0.477–0.547) | **0.436** (0.397–0.477) | **0.651** (0.628–0.667) | **0.449** (0.408–0.491) | **0.19** (0.11–0.26) | **0.80** (0.77–0.82) | **0.78** (0.76–0.81) | **0.83** (0.79–0.85) | **0.62** (0.58–0.65) | **0.00** (0.00–0.00) | 0.102 | **1179** (1141–1208) |
| tracker_v2, 1000 (ES2010 only) | `tk-v2-w1000_tracker_v2_dev_20261208_042743` | 107 | 0.364 | 0.796 | 0.500 | 0.500 | – | 0.500 | 0.31 | 0.90 | – | 0.77 | 0.51 | 0.00 | 0.060 | 702 |
| tracker_v3, 400 (ES2010 only) | `tk-v3-w400_tracker_v3_dev_20261208_042743` | 65 | 0.523 | 0.694 | 0.596 | 0.579 | – | 0.596 | 0.29 | 0.68 | – | 0.82 | 0.59 | 0.00 | 0.044 | 505 |
| tracker_v3, 1000 (ES2010 only) | `tk-v3-w1000_tracker_v3_dev_20261208_042743` | 55 | 0.582 | 0.653 | 0.615 | 0.654 | – | 0.615 | 0.29 | 0.88 | – | 0.84 | 0.59 | 0.00 | 0.036 | 423 |
| tracker_v3, 1000 (all DEV) | `luna-high-r1_tracker_v3_dev_20261208_043837` | 95 | 0.600 | 0.655 | 0.626 | 0.626 | 0.683 | 0.580 | 0.31 | 0.91 | 0.89 | 0.86 | 0.77 | 0.00 | 0.046 | 514 |
| tracker_v3, 1000 (all DEV) | `luna-high-r2_tracker_v3_dev_20261208_043837` | 99 | 0.586 | 0.667 | 0.624 | 0.548 | 0.703 | 0.571 | 0.28 | 0.91 | 0.88 | 0.93 | 0.74 | 0.00 | 0.048 | 530 |
| tracker_v3, 1000 (all DEV) | `luna-high-r3_tracker_v3_dev_20261208_043837` | 95 | 0.642 | 0.701 | 0.670 | 0.626 | 0.763 | 0.604 | 0.19 | 0.87 | 0.79 | 0.84 | 0.70 | 0.00 | 0.051 | 567 |
| **tracker_v3, 1000 (all DEV)** | mean of 3 | **96** (95–99) | **0.609** (0.586–0.642) | **0.674** (0.655–0.701) | **0.640** (0.624–0.670) | **0.600** (0.548–0.626) | **0.716** (0.683–0.763) | **0.585** (0.571–0.604) | **0.26** (0.19–0.31) | **0.90** (0.87–0.91) | **0.86** (0.79–0.89) | **0.88** (0.84–0.93) | **0.74** (0.70–0.77) | **0.00** (0.00–0.00) | 0.048 | **537** (514–567) |
| tracker_v4, 1000 (ES2010 only) | `tk-v4-w1000_tracker_v4_dev_20261208_045002` | 52 | 0.712 | 0.755 | 0.733 | 0.752 | – | 0.733 | 0.76 | 0.92 | – | 0.92 | 0.81 | 0.00 | 0.027 | 309 |
| tracker_v4, 1000 (all DEV, final) | `luna-high-r1_tracker_v4_dev_20261208_045541` | 95 | 0.642 | 0.701 | 0.670 | 0.670 | 0.684 | 0.660 | 0.50 | 0.84 | 0.78 | 0.92 | 0.87 | 0.00 | 0.043 | 466 |
| tracker_v4, 1000 (all DEV, final) | `luna-high-r2_tracker_v4_dev_20261208_045541` | 106 | 0.604 | 0.736 | 0.663 | 0.642 | 0.651 | 0.673 | 0.50 | 0.91 | 0.93 | 0.91 | 0.80 | 0.00 | 0.049 | 541 |
| tracker_v4, 1000 (all DEV, final) | `luna-high-r3_tracker_v4_dev_20261208_045541` | 93 | 0.656 | 0.701 | 0.678 | 0.644 | 0.709 | 0.653 | 0.58 | 0.89 | 0.86 | 0.93 | 0.85 | 0.00 | 0.044 | 497 |
| **tracker_v4, 1000 (all DEV, final)** | mean of 3 | **98** (93–106) | **0.634** (0.604–0.656) | **0.713** (0.701–0.736) | **0.670** (0.663–0.678) | **0.652** (0.642–0.670) | **0.681** (0.651–0.709) | **0.662** (0.653–0.673) | **0.53** (0.50–0.58) | **0.88** (0.84–0.91) | **0.85** (0.78–0.93) | **0.92** (0.91–0.93) | **0.84** (0.80–0.87) | **0.00** (0.00–0.00) | 0.045 | **501** (466–541) |

P / R / F1 use `match` (evidence + action/object); `F1 match2` uses owner + action + object. Owner acc ignores case, punctuation and titles. Unsupported = predictions whose evidence is not found in the document.

## Notes

- tracker_v1: v6 label definitions, output as operations. tracker_v2: + create a suggestion only for a concrete task (opinions and thinking aloud are not suggestions). tracker_v3: + in project meetings, agenda talk and loose design ideas are not commitments; revise only when the commitment itself changes. tracker_v4 (final): + in project meetings, presenting or reporting on assigned work means it is done (complete it). Exact texts: src/prompt.py (TRACKER_PROMPTS).
- Window = words of NEW lines per call; context = words of earlier lines shown for context only. 400/120 was the first setting; 1000/200 the final one (config.yaml).
- Path of the development: the King County test (v1 -> v2) fixed over-extraction of council remarks. The first full DEV run of v2 then showed AMI precision 0.30 (139 records for 49 gold: agenda talk, design ideas, repeated revisions of team plans). On ES2010, larger windows alone helped a little (F1 0.45 -> 0.50); the v3 prompt helped more (0.60 at 400 words, 0.62 at 1000 words, which is also cheapest). v3 with 1000-word windows was run 3 times on all of DEV: F1 0.64, but revision links only 0.26 (direct baseline 0.60): it issued 7-8 complete operations where the gold has 14 completions. In AMI, completion is mostly implicit (the person presents the work they were given), which a window-by-window reader misses. tracker_v4 says so: ES2010 F1 0.62 -> 0.73, links 0.29 -> 0.76; then 3 runs on all of DEV.
- Decision (Dec 8): tracker_v4, 1000-word windows, 200 words of context.
