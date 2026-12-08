# The three systems on DEV with the final settings (luna-high, 3 runs each)

Made by `python -m src.compare_runs results/dev_final/systems.json` from the scored run folders; do not edit by hand. Group rows: mean (min–max) over the runs.

| Group | Run | Pred | P | R | F1 | F1 match2 | F1 MB | F1 AMI | Link F1 | Owner acc | Owner acc MB | Force acc | Status acc | Unsupported | Cost $ | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | `luna-high-r1_direct_v7_dev_20261208_035155` | 103 | 0.621 | 0.736 | 0.674 | 0.632 | 0.598 | 0.738 | 0.60 | 0.91 | 0.85 | 0.86 | 0.88 | 0.02 | 0.029 | 285 |
| direct | `luna-high-r2_direct_v7_dev_20261208_035155` | 99 | 0.646 | 0.736 | 0.688 | 0.645 | 0.629 | 0.742 | 0.65 | 0.83 | 0.75 | 0.91 | 0.92 | 0.05 | 0.029 | 312 |
| direct | `luna-high-r3_direct_v7_dev_20261208_035155` | 76 | 0.750 | 0.655 | 0.699 | 0.699 | 0.693 | 0.705 | 0.56 | 0.93 | 0.88 | 0.93 | 0.95 | 0.01 | 0.025 | 252 |
| **direct** | mean of 3 | **93** (76–103) | **0.673** (0.621–0.750) | **0.709** (0.655–0.736) | **0.687** (0.674–0.699) | **0.659** (0.632–0.699) | **0.640** (0.598–0.693) | **0.728** (0.705–0.742) | **0.60** (0.56–0.65) | **0.89** (0.83–0.93) | **0.83** (0.75–0.88) | **0.90** (0.86–0.93) | **0.91** (0.88–0.95) | **0.03** (0.01–0.05) | 0.028 | **283** (252–312) |
| summarize-then-extract | `luna-high_summarize_direct_v7_dev_20261208_040435` | 44 | 0.455 | 0.230 | 0.305 | 0.336 | 0.281 | 0.328 | 0.00 | 0.85 | 0.89 | 0.85 | 0.55 | 0.98 | 0.014 | 167 |
| summarize-then-extract | `luna-high-r2_summarize_direct_v7_dev_20261208_040754` | 53 | 0.528 | 0.322 | 0.400 | 0.429 | 0.295 | 0.481 | 0.37 | 0.89 | 0.78 | 0.93 | 0.82 | 0.89 | 0.017 | 201 |
| summarize-then-extract | `luna-high-r3_summarize_direct_v7_dev_20261208_040754` | 57 | 0.439 | 0.287 | 0.347 | 0.444 | 0.273 | 0.410 | 0.09 | 0.72 | 0.67 | 0.80 | 0.52 | 0.98 | 0.015 | 189 |
| **summarize-then-extract** | mean of 3 | **51** (44–57) | **0.474** (0.439–0.528) | **0.280** (0.230–0.322) | **0.351** (0.305–0.400) | **0.403** (0.336–0.444) | **0.283** (0.273–0.295) | **0.407** (0.328–0.481) | **0.15** (0.00–0.37) | **0.82** (0.72–0.89) | **0.78** (0.67–0.89) | **0.86** (0.80–0.93) | **0.63** (0.52–0.82) | **0.95** (0.89–0.98) | 0.015 | **186** (167–201) |
| tracker | `luna-high-r1_tracker_v4_dev_20261208_045541` | 95 | 0.642 | 0.701 | 0.670 | 0.670 | 0.684 | 0.660 | 0.50 | 0.84 | 0.78 | 0.92 | 0.87 | 0.00 | 0.043 | 466 |
| tracker | `luna-high-r2_tracker_v4_dev_20261208_045541` | 106 | 0.604 | 0.736 | 0.663 | 0.642 | 0.651 | 0.673 | 0.50 | 0.91 | 0.93 | 0.91 | 0.80 | 0.00 | 0.049 | 541 |
| tracker | `luna-high-r3_tracker_v4_dev_20261208_045541` | 93 | 0.656 | 0.701 | 0.678 | 0.644 | 0.709 | 0.653 | 0.58 | 0.89 | 0.86 | 0.93 | 0.85 | 0.00 | 0.044 | 497 |
| **tracker** | mean of 3 | **98** (93–106) | **0.634** (0.604–0.656) | **0.713** (0.701–0.736) | **0.670** (0.663–0.678) | **0.652** (0.642–0.670) | **0.681** (0.651–0.709) | **0.662** (0.653–0.673) | **0.53** (0.50–0.58) | **0.88** (0.84–0.91) | **0.85** (0.78–0.93) | **0.92** (0.91–0.93) | **0.84** (0.80–0.87) | **0.00** (0.00–0.00) | 0.045 | **501** (466–541) |

P / R / F1 use `match` (evidence + action/object); `F1 match2` uses owner + action + object. Owner acc ignores case, punctuation and titles. Unsupported = predictions whose evidence is not found in the document.

## Paired bootstrap over meetings (A − B)

| A | B | Matcher | F1 A | F1 B | A − B | 95% CI | p (two-sided) | Meetings |
|---|---|---|---|---|---|---|---|---|
| direct | summarize-then-extract | `match` | 0.686 | 0.352 | **+0.335** | [+0.254, +0.415] | 0.0002 | 9 |
| direct | summarize-then-extract | `match2` | 0.657 | 0.405 | **+0.252** | [+0.159, +0.374] | 0.0002 | 9 |
| direct | tracker | `match` | 0.686 | 0.670 | **+0.016** | [-0.039, +0.076] | 0.5538 | 9 |
| direct | tracker | `match2` | 0.657 | 0.652 | **+0.005** | [-0.034, +0.065] | 0.8220 | 9 |
| tracker | summarize-then-extract | `match` | 0.670 | 0.352 | **+0.318** | [+0.229, +0.396] | 0.0002 | 9 |
| tracker | summarize-then-extract | `match2` | 0.652 | 0.405 | **+0.247** | [+0.174, +0.335] | 0.0002 | 9 |

10,000 resamples of meetings, seed 0. Repeated runs of a system are pooled per meeting (counts summed), so F1 here is the micro F1 over all its runs. p = twice the share of resamples on the other side of zero.

## Notes

- Final settings, frozen before TEST: direct = direct_v7; summarize-then-extract = summary_v1 + direct_v7 on the summaries; tracker = tracker_v4 with 1000-word windows and 200 words of context. Model: gpt-6-luna, reasoning effort high (config.yaml).
- Summarize-then-extract quotes the summaries, so its evidence is 'unsupported' by design and the evidence matcher (match) understates it; compare it under match2.
- Repeated runs of one system differ (reasoning models take no temperature); group rows give the mean and range. The paired bootstrap pools each system's 3 runs per meeting.
- DEV was used to tune all three systems, so these numbers are optimistic; TEST gives the real comparison.
