# The three systems on TEST (luna-high, 3 runs each, run once after the freeze)

Made by `python -m src.compare_runs results/test/systems.json` from the scored run folders; do not edit by hand. Group rows: mean (min–max) over the runs.

| Group | Run | Pred | P | R | F1 | P match2 | R match2 | F1 match2 | F1 MB | F1 AMI | F1 MB match2 | F1 AMI match2 | Link F1 | Cross-meeting link R | Owner acc | Named owner acc | Owner acc MB | Force acc | Status acc | Unsupported | Cost $ | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | `luna-high-r1_direct_v7_test_20261208_065347` | 111 | 0.631 | 0.511 | 0.565 | 0.586 | 0.474 | 0.524 | 0.508 | 0.584 | 0.349 | 0.584 | 0.30 | 0.35 | 0.83 | 0.85 | 0.50 | 0.74 | 0.81 | 0.02 | 0.044 | 416 |
| direct | `luna-high-r2_direct_v7_test_20261208_065346` | 128 | 0.633 | 0.591 | 0.611 | 0.570 | 0.533 | 0.551 | 0.615 | 0.610 | 0.492 | 0.570 | 0.37 | 0.45 | 0.72 | 0.74 | 0.65 | 0.77 | 0.83 | 0.05 | 0.045 | 503 |
| direct | `luna-high-r3_direct_v7_test_20261208_065345` | 118 | 0.627 | 0.540 | 0.580 | 0.568 | 0.489 | 0.525 | 0.577 | 0.581 | 0.462 | 0.542 | 0.24 | 0.29 | 0.81 | 0.82 | 0.53 | 0.68 | 0.81 | 0.05 | 0.046 | 495 |
| **direct** | mean of 3 | **119** (111–128) | **0.630** (0.627–0.633) | **0.547** (0.511–0.591) | **0.585** (0.565–0.611) | **0.575** (0.568–0.586) | **0.499** (0.474–0.533) | **0.534** (0.524–0.551) | **0.567** (0.508–0.615) | **0.592** (0.581–0.610) | **0.434** (0.349–0.492) | **0.565** (0.542–0.584) | **0.30** (0.24–0.37) | **0.37** (0.29–0.45) | **0.79** (0.72–0.83) | **0.80** (0.74–0.85) | **0.56** (0.50–0.65) | **0.73** (0.68–0.77) | **0.82** (0.81–0.83) | **0.04** (0.02–0.05) | 0.045 | **471** (416–503) |
| summarize-then-extract | `luna-high-r1_summarize_direct_v7_test_20261208_065346` | 117 | 0.308 | 0.263 | 0.283 | 0.419 | 0.358 | 0.386 | 0.344 | 0.263 | 0.344 | 0.400 | 0.09 | 0.06 | 0.53 | 0.56 | 0.36 | 0.67 | 0.47 | 1.00 | 0.040 | 454 |
| summarize-then-extract | `luna-high-r2_summarize_direct_v7_test_20261208_065344` | 92 | 0.283 | 0.190 | 0.227 | 0.391 | 0.263 | 0.314 | 0.207 | 0.234 | 0.241 | 0.339 | 0.04 | 0.00 | 0.73 | 0.83 | 0.50 | 0.54 | 0.31 | 1.00 | 0.037 | 428 |
| summarize-then-extract | `luna-high-r3_summarize_direct_v7_test_20261208_065345` | 86 | 0.349 | 0.219 | 0.269 | 0.442 | 0.277 | 0.341 | 0.222 | 0.284 | 0.259 | 0.367 | 0.07 | 0.06 | 0.70 | 0.76 | 0.33 | 0.70 | 0.50 | 1.00 | 0.040 | 394 |
| **summarize-then-extract** | mean of 3 | **98** (86–117) | **0.313** (0.283–0.349) | **0.224** (0.190–0.263) | **0.260** (0.227–0.283) | **0.417** (0.391–0.442) | **0.299** (0.263–0.358) | **0.347** (0.314–0.386) | **0.258** (0.207–0.344) | **0.260** (0.234–0.284) | **0.281** (0.241–0.344) | **0.369** (0.339–0.400) | **0.06** (0.04–0.09) | **0.04** (0.00–0.06) | **0.65** (0.53–0.73) | **0.72** (0.56–0.83) | **0.40** (0.33–0.50) | **0.64** (0.54–0.70) | **0.43** (0.31–0.50) | **1.00** (1.00–1.00) | 0.039 | **425** (394–454) |
| tracker | `luna-high-r1_tracker_v4_test_20261208_065344` | 155 | 0.613 | 0.693 | 0.651 | 0.555 | 0.628 | 0.589 | 0.615 | 0.658 | 0.423 | 0.625 | 0.29 | 0.32 | 0.76 | 0.72 | 0.62 | 0.71 | 0.68 | 0.00 | 0.097 | 1070 |
| tracker | `luna-high-r2_tracker_v4_test_20261208_065346` | 143 | 0.615 | 0.642 | 0.629 | 0.517 | 0.540 | 0.529 | 0.607 | 0.634 | 0.429 | 0.554 | 0.28 | 0.35 | 0.65 | 0.60 | 0.71 | 0.80 | 0.72 | 0.00 | 0.091 | 1004 |
| tracker | `luna-high-r3_tracker_v4_test_20261208_065345` | 152 | 0.592 | 0.657 | 0.623 | 0.513 | 0.569 | 0.540 | 0.481 | 0.655 | 0.407 | 0.570 | 0.25 | 0.29 | 0.68 | 0.66 | 0.62 | 0.68 | 0.73 | 0.00 | 0.101 | 1138 |
| **tracker** | mean of 3 | **150** (143–155) | **0.607** (0.592–0.615) | **0.664** (0.642–0.693) | **0.634** (0.623–0.651) | **0.528** (0.513–0.555) | **0.579** (0.540–0.628) | **0.552** (0.529–0.589) | **0.568** (0.481–0.615) | **0.649** (0.634–0.658) | **0.420** (0.407–0.429) | **0.583** (0.554–0.625) | **0.27** (0.25–0.29) | **0.32** (0.29–0.35) | **0.69** (0.65–0.76) | **0.66** (0.60–0.72) | **0.65** (0.62–0.71) | **0.73** (0.68–0.80) | **0.71** (0.68–0.73) | **0.00** (0.00–0.00) | 0.096 | **1071** (1004–1138) |

P / R / F1 use `match` (evidence + action/object); columns marked match2 use owner + action + object. Link and field columns use `match` pairs. Cross-meeting link R = share of gold revision links that cross meetings which the run recovers. Owner acc ignores case, punctuation and titles; named owner acc counts only pairs whose gold owner is a named person, role or body (not `unknown` or `Team`). Unsupported = predictions whose evidence is not found in the document.

## Paired bootstrap over meetings (A − B)

| A | B | Matcher | F1 A | F1 B | A − B | 95% CI | p (two-sided) | Meetings |
|---|---|---|---|---|---|---|---|---|
| direct | summarize-then-extract | `match` | 0.586 | 0.261 | **+0.325** | [+0.252, +0.398] | 0.0000 | 15 |
| direct | summarize-then-extract | `match2` | 0.534 | 0.348 | **+0.185** | [+0.146, +0.228] | 0.0000 | 15 |
| direct | tracker | `match` | 0.586 | 0.634 | **-0.048** | [-0.104, +0.011] | 0.1154 | 15 |
| direct | tracker | `match2` | 0.534 | 0.553 | **-0.019** | [-0.067, +0.046] | 0.5228 | 15 |
| tracker | summarize-then-extract | `match` | 0.634 | 0.261 | **+0.374** | [+0.273, +0.463] | 0.0000 | 15 |
| tracker | summarize-then-extract | `match2` | 0.553 | 0.348 | **+0.204** | [+0.133, +0.268] | 0.0000 | 15 |

10,000 resamples of meetings, seed 0. Repeated runs of a system are pooled per meeting (counts summed), so F1 here is the micro F1 over all its runs. p = twice the share of resamples on the other side of zero.

## Notes

- TEST was run once, after the freeze (results/freeze/, commit dbea2f3); every run passed `python -m src.freeze check`. Final settings: direct = direct_v7; summarize-then-extract = summary_v1 + direct_v7 on the summaries; tracker = tracker_v4 with 1000-word windows and 200 words of context. Model: gpt-6-luna, reasoning effort high, max_tokens 100000.
- Analysis plan fixed before TEST (results/paper_notes.md, decision log #19): a difference is claimed only if its 95% CI excludes 0 under both matchers. Revision links are described, not tested.
- Summarize-then-extract quotes the summaries, so its evidence is 'unsupported' by design and the evidence matcher (match) understates it; compare it under match2.
- TEST gold: 137 records in 15 meetings, 80% AMI (ES2006 68, ES2007 41; MeetingBank 28 in 7 meetings), so overall numbers mostly reflect AMI. 44 revision links, 31 across meetings.
- Repeated runs of one system differ (reasoning models take no temperature); group rows give the mean and range. The paired bootstrap pools each system's 3 runs per meeting; AMI meetings of one series are not independent, so its CIs are somewhat too narrow.
