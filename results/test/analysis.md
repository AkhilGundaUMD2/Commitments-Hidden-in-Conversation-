# TEST: secondary analyses

Made by `python -m src.test_analysis` from the TEST runs in `results/test/systems.json` (offline; every run re-scored in memory with `src.score`, reproducing its `metrics.json`). The **primary** result and the decision rule are in `systems.md` and in `results/paper_notes.md` (decision log #19). Everything here is secondary: numbers the midterm report promised (RQ1–RQ4, hypothesis i) and robustness checks added after TEST (decision log #20–#23). Runs: 3 per system; "pooled" = the 3 runs' counts summed; "mean (min–max)" = over the 3 runs.

## 1. Each system's F1 with a 95% CI

Runs pooled; bootstrap over the 15 TEST meetings (10,000 resamples, seed 0).

| System | `match` F1 [95% CI] | `match2` F1 [95% CI] |
|---|---|---|
| direct | 0.586 [0.536, 0.634] | 0.534 [0.467, 0.588] |
| tracker | 0.634 [0.568, 0.686] | 0.553 [0.453, 0.618] |
| summarize-then-extract | 0.261 [0.179, 0.342] | 0.348 [0.276, 0.412] |

## 2. Field accuracy on matched pairs (midterm: all fields)

Mean (min–max) over the 3 runs, each run's accuracy over its own matched pairs (as in `systems.md`). Force, status, uncertainty: exact. Action, object, deadline, condition: token-set similarity ≥ 80. Owner: relaxed (case, punctuation, titles ignored); named = gold owner is a named person, role or body. κ = Cohen's kappa of the system's label against gold on matched pairs. **Uncertainty is not a reliable target:** the annotators' own κ on it was ≈ 0 (`results/agreement/`).

**On `match` pairs**

| System | Pairs | Force | Status | Owner | Named owner | Action | Object | Deadline | Condition | Uncertainty | κ force | κ status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | 75 | 0.73 (0.68–0.77) | 0.82 (0.81–0.83) | 0.79 (0.72–0.83) | 0.80 (0.74–0.85) | 0.54 (0.44–0.63) | 0.66 (0.59–0.74) | 0.74 (0.70–0.77) | 0.96 (0.95–0.97) | 0.94 (0.93–0.95) | 0.53 (0.42–0.62) | 0.74 (0.73–0.76) |
| tracker | 91 | 0.73 (0.68–0.80) | 0.71 (0.68–0.73) | 0.69 (0.65–0.76) | 0.66 (0.60–0.72) | 0.59 (0.56–0.62) | 0.63 (0.62–0.63) | 0.68 (0.61–0.76) | 0.93 (0.92–0.94) | 0.92 (0.90–0.94) | 0.57 (0.48–0.68) | 0.60 (0.57–0.63) |
| summarize-then-extract | 31 | 0.64 (0.54–0.70) | 0.43 (0.31–0.50) | 0.65 (0.53–0.73) | 0.72 (0.56–0.83) | 0.36 (0.33–0.38) | 0.72 (0.65–0.77) | 0.56 (0.53–0.61) | 0.90 (0.85–0.94) | 0.93 (0.92–0.94) | 0.32 (0.12–0.49) | 0.20 (0.04–0.31) |

**On `match2` pairs**

| System | Pairs | Force | Status | Owner | Named owner | Action | Object | Deadline | Condition | Uncertainty | κ force | κ status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | 68 | 0.73 (0.69–0.77) | 0.79 (0.78–0.79) | 0.88 (0.81–0.91) | 0.89 (0.80–0.94) | 0.55 (0.46–0.66) | 0.74 (0.70–0.79) | 0.72 (0.69–0.75) | 0.97 (0.96–0.98) | 0.95 (0.93–0.96) | 0.53 (0.42–0.62) | 0.69 (0.69–0.70) |
| tracker | 79 | 0.73 (0.68–0.81) | 0.67 (0.64–0.69) | 0.76 (0.70–0.84) | 0.74 (0.68–0.81) | 0.65 (0.63–0.69) | 0.71 (0.69–0.72) | 0.69 (0.61–0.77) | 0.93 (0.92–0.94) | 0.93 (0.89–0.95) | 0.55 (0.47–0.69) | 0.53 (0.49–0.56) |
| summarize-then-extract | 41 | 0.68 (0.64–0.71) | 0.51 (0.36–0.63) | 0.80 (0.73–0.87) | 0.85 (0.74–0.92) | 0.34 (0.29–0.39) | 0.59 (0.50–0.65) | 0.56 (0.53–0.61) | 0.93 (0.89–0.96) | 0.94 (0.92–0.96) | 0.39 (0.33–0.44) | 0.31 (0.13–0.49) |

## 3. Force confusion matrix (RQ1)

Matched pairs under `match`, counts summed over the 3 runs. Rows: gold force; columns: predicted.

**direct**

| gold \ pred | suggestion | intention | conditional_promise | firm_commitment | total | recall |
|---|---|---|---|---|---|---|
| suggestion | 27 | 3 | 0 | 1 | 31 | 0.87 |
| intention | 1 | 33 | 0 | 24 | 58 | 0.57 |
| conditional_promise | 0 | 3 | 3 | 1 | 7 | 0.43 |
| firm_commitment | 6 | 21 | 1 | 101 | 129 | 0.78 |

**tracker**

| gold \ pred | suggestion | intention | conditional_promise | firm_commitment | total | recall |
|---|---|---|---|---|---|---|
| suggestion | 33 | 6 | 2 | 0 | 41 | 0.80 |
| intention | 0 | 50 | 0 | 16 | 66 | 0.76 |
| conditional_promise | 1 | 8 | 4 | 0 | 13 | 0.31 |
| firm_commitment | 8 | 28 | 6 | 111 | 153 | 0.73 |

**summarize-then-extract**

| gold \ pred | suggestion | intention | conditional_promise | firm_commitment | total | recall |
|---|---|---|---|---|---|---|
| suggestion | 9 | 2 | 0 | 8 | 19 | 0.47 |
| intention | 1 | 3 | 0 | 11 | 15 | 0.20 |
| conditional_promise | 0 | 0 | 3 | 2 | 5 | 0.60 |
| firm_commitment | 5 | 3 | 1 | 44 | 53 | 0.83 |

## 4. Completion and cancellation (RQ3)

Gold records whose status is completed or cancelled. Found = matched (under `match`); right status = matched and the predicted status equals the gold status. Rates pooled over the 3 runs (denominator 3 × gold).

| Gold status | Gold records | System | Found | Right status, if found | Found and right |
|---|---|---|---|---|---|
| completed | 39 | direct | 0.60 | 0.76 | 0.45 |
| completed | 39 | tracker | 0.62 | 0.75 | 0.46 |
| completed | 39 | summarize-then-extract | 0.09 | 0.50 | 0.04 |
| cancelled | 1 | direct | 0.00 | – | 0.00 |
| cancelled | 1 | tracker | 0.67 | 0.00 | 0.00 |
| cancelled | 1 | summarize-then-extract | 0.00 | – | 0.00 |

TEST has a single cancelled record, so cancellation cannot be measured on this data.

## 5. Revision links by kind of change (RQ3)

The 44 gold revision links in TEST, by what changes from the old to the new version (a link can count in several rows). Found = the system links the two matched versions (`match` pairs, as in Link F1); found and right = also the changed field is right in the new version. Pooled over the 3 runs (denominator 3 × links). Small counts: describe, don't test.

| Kind of change | Gold links | System | Found | Found and right |
|---|---|---|---|---|
| completion | 23 | direct | 0.52 | 0.48 |
| completion | 23 | tracker | 0.38 | 0.36 |
| completion | 23 | summarize-then-extract | 0.09 | 0.06 |
| cancellation | 1 | direct | 0.00 | 0.00 |
| cancellation | 1 | tracker | 0.00 | 0.00 |
| cancellation | 1 | summarize-then-extract | 0.00 | 0.00 |
| reassignment | 2 | direct | 0.50 | 0.00 |
| reassignment | 2 | tracker | 0.00 | 0.00 |
| reassignment | 2 | summarize-then-extract | 0.33 | 0.00 |
| deadline change | 14 | direct | 0.29 | 0.05 |
| deadline change | 14 | tracker | 0.33 | 0.05 |
| deadline change | 14 | summarize-then-extract | 0.05 | 0.02 |
| force change | 11 | direct | 0.03 | 0.03 |
| force change | 11 | tracker | 0.24 | 0.09 |
| force change | 11 | summarize-then-extract | 0.00 | 0.00 |
| action/object change | 17 | direct | 0.16 | 0.06 |
| action/object change | 17 | tracker | 0.12 | 0.02 |
| action/object change | 17 | summarize-then-extract | 0.04 | 0.04 |

## 6. Evidence P/R/F1 on `match2` pairs (RQ2)

Each quote is mapped to the transcript sentences it covers (a sentence counts if the aligned quote covers at least a third of the shorter of the two). Per matched pair, the system's cited sentences are compared with the gold's; micro over pairs. `match2` pairs are used because `match` pairs records partly by evidence overlap, which would inflate this. Summarize-then-extract quotes its summaries, so its evidence is mostly not in the transcript by design.

Check of the mapping: 137 of 137 gold records (100%) map to at least one transcript sentence.

| System | Evidence P | Evidence R | Evidence F1 | Pairs citing ≥ 1 gold sentence |
|---|---|---|---|---|
| direct | 0.628 (0.554–0.683) | 0.386 (0.352–0.415) | 0.478 (0.431–0.516) | 0.82 (0.79–0.86) |
| tracker | 0.596 (0.563–0.627) | 0.401 (0.389–0.413) | 0.479 (0.472–0.489) | 0.80 (0.77–0.83) |
| summarize-then-extract | – | 0.000 (0.000–0.000) | – | 0.00 (0.00–0.00) |

## 7. Midterm hypothesis (i): paired tests on fields and links

The midterm report hypothesized that the tracker beats both baselines on F1 and on owner, condition, timing, revision and completion accuracy, with paired-bootstrap 95% CIs excluding zero. F1 is the primary comparison (`systems.md`). Here, as secondary tests: field accuracies are compared **on the gold records both systems matched** (each record's correctness averaged over the runs that matched it), so both systems are judged on the same records; links compare link F1 with runs pooled per meeting (a link belongs to the meeting of its newer version; a link is correct if both ends are paired with the two ends of a gold link, under each matcher). Bootstrap over meetings, 10,000 resamples, seed 0. Same rule as the primary result: a difference counts only if the CI excludes 0 under both matchers.

| Comparison | Metric | Records (links) | A vs B (`match`) | A − B `match` [95% CI] | A − B `match2` [95% CI] | Verdict |
|---|---|---|---|---|---|---|
| tracker − direct | Named-owner accuracy | 76 | 0.65 vs 0.80 | -0.154 [-0.300, -0.034] | -0.152 [-0.309, -0.018] | **direct better** |
| tracker − direct | Condition accuracy | 97 | 0.95 vs 0.94 | +0.009 [-0.014, +0.045] | -0.008 [-0.039, +0.037] | no difference detected |
| tracker − direct | Deadline (timing) accuracy | 97 | 0.63 vs 0.75 | -0.125 [-0.224, -0.034] | -0.083 [-0.198, +0.036] | no difference detected |
| tracker − direct | Completion accuracy | 28 | 0.79 vs 0.79 | +0.006 [-0.045, +0.167] | -0.090 [-0.172, +0.095] | no difference detected |
| tracker − direct | Revision link F1 | 44 | 0.27 vs 0.30 | -0.030 [-0.126, +0.063] | -0.036 [-0.142, +0.052] | no difference detected |
| tracker − summarize-then-extract | Named-owner accuracy | 34 | 0.74 vs 0.65 | +0.088 [-0.129, +0.280] | +0.000 [-0.191, +0.167] | no difference detected |
| tracker − summarize-then-extract | Condition accuracy | 47 | 0.90 vs 0.88 | +0.021 [-0.042, +0.098] | -0.003 [-0.056, +0.045] | no difference detected |
| tracker − summarize-then-extract | Deadline (timing) accuracy | 47 | 0.62 vs 0.61 | +0.014 [-0.167, +0.150] | +0.023 [-0.151, +0.194] | no difference detected |
| tracker − summarize-then-extract | Completion accuracy | 6 | 0.83 vs 0.67 | +0.167 [+0.000, +0.429] | +0.244 [+0.014, +0.600] | no difference detected |
| tracker − summarize-then-extract | Revision link F1 | 44 | 0.27 vs 0.06 | +0.207 [+0.087, +0.266] | +0.126 [-0.002, +0.211] | no difference detected |

Records = gold records matched by both systems under `match` (for links: gold links). Hypothesis (i) holds only if the tracker is better in every row; read the verdicts row by row.

## 8. Threshold sensitivity of the primary comparisons (robustness, added after TEST)

Both matchers' thresholds set to 0.5, 0.6 (frozen) and 0.7, runs re-scored in memory, same paired bootstrap. Verdicts use the decision rule (CI excludes 0 under both matchers).

| Threshold | Comparison | `match` A − B [95% CI] | `match2` A − B [95% CI] | Verdict |
|---|---|---|---|---|
| 0.5 | direct − summarize-then-extract | +0.194 [+0.143, +0.256] | +0.159 [+0.085, +0.221] | **direct better** |
| 0.5 | direct − tracker | -0.047 [-0.110, +0.018] | -0.018 [-0.098, +0.059] | no difference detected |
| 0.5 | tracker − summarize-then-extract | +0.241 [+0.179, +0.303] | +0.178 [+0.114, +0.237] | **tracker better** |
| 0.5 | F1 (`match` / `match2`) | direct 0.661 / 0.669, tracker 0.708 / 0.688, summarize 0.467 / 0.510 |  |  |
| 0.6 | direct − summarize-then-extract | +0.325 [+0.252, +0.398] | +0.185 [+0.146, +0.228] | **direct better** |
| 0.6 | direct − tracker | -0.048 [-0.104, +0.011] | -0.019 [-0.067, +0.046] | no difference detected |
| 0.6 | tracker − summarize-then-extract | +0.374 [+0.273, +0.463] | +0.204 [+0.133, +0.268] | **tracker better** |
| 0.6 | F1 (`match` / `match2`) | direct 0.586 / 0.534, tracker 0.634 / 0.553, summarize 0.261 / 0.348 |  |  |
| 0.7 | direct − summarize-then-extract | +0.420 [+0.355, +0.481] | +0.223 [+0.164, +0.285] | **direct better** |
| 0.7 | direct − tracker | -0.052 [-0.098, -0.001] | +0.043 [-0.002, +0.095] | no difference detected |
| 0.7 | tracker − summarize-then-extract | +0.471 [+0.366, +0.562] | +0.179 [+0.103, +0.257] | **tracker better** |
| 0.7 | F1 (`match` / `match2`) | direct 0.510 / 0.466, tracker 0.562 / 0.423, summarize 0.091 / 0.244 |  |  |

## 9. DEV vs TEST, every metric of the main tables (RQ4)

Means over the 3 runs of each split (`results/dev_final/systems.csv`, `results/test/systems.csv`). DEV was used for tuning, so DEV numbers are optimistic; TEST also has longer AMI series and is 80% AMI.

| Metric | direct DEV | direct TEST | direct Δ | tracker DEV | tracker TEST | tracker Δ | summarize DEV | summarize TEST | summarize Δ |
|---|---|---|---|---|---|---|---|---|---|
| Pred | 93 | 119 | +26 | 98 | 150 | +52 | 51 | 98 | +47 |
| P | 0.673 | 0.630 | −0.042 | 0.634 | 0.607 | −0.027 | 0.474 | 0.313 | −0.161 |
| R | 0.709 | 0.547 | −0.161 | 0.713 | 0.664 | −0.048 | 0.280 | 0.224 | −0.056 |
| F1 | 0.687 | 0.585 | −0.102 | 0.670 | 0.634 | −0.036 | 0.351 | 0.260 | −0.091 |
| P match2 | 0.646 | 0.575 | −0.072 | 0.617 | 0.528 | −0.088 | 0.542 | 0.417 | −0.125 |
| R match2 | 0.678 | 0.499 | −0.179 | 0.693 | 0.579 | −0.114 | 0.322 | 0.299 | −0.023 |
| F1 match2 | 0.659 | 0.534 | −0.125 | 0.652 | 0.552 | −0.100 | 0.403 | 0.347 | −0.056 |
| F1 MB | 0.640 | 0.567 | −0.073 | 0.681 | 0.568 | −0.113 | 0.283 | 0.258 | −0.025 |
| F1 AMI | 0.728 | 0.592 | −0.137 | 0.662 | 0.649 | −0.013 | 0.407 | 0.260 | −0.146 |
| F1 MB match2 | 0.583 | 0.434 | −0.149 | 0.581 | 0.420 | −0.161 | 0.292 | 0.281 | −0.011 |
| F1 AMI match2 | 0.725 | 0.565 | −0.159 | 0.707 | 0.583 | −0.124 | 0.494 | 0.369 | −0.126 |
| Link F1 | 0.60 | 0.30 | −0.30 | 0.53 | 0.27 | −0.26 | 0.15 | 0.06 | −0.09 |
| Cross-meeting link R | 0.63 | 0.37 | −0.26 | 0.51 | 0.32 | −0.19 | 0.12 | 0.04 | −0.07 |
| Owner acc | 0.89 | 0.79 | −0.10 | 0.88 | 0.69 | −0.18 | 0.82 | 0.65 | −0.17 |
| Named owner acc | 0.78 | 0.80 | +0.02 | 0.78 | 0.66 | −0.12 | 0.80 | 0.72 | −0.08 |
| Owner acc MB | 0.83 | 0.56 | −0.27 | 0.85 | 0.65 | −0.20 | 0.78 | 0.40 | −0.38 |
| Force acc | 0.90 | 0.73 | −0.17 | 0.92 | 0.73 | −0.19 | 0.86 | 0.64 | −0.22 |
| Status acc | 0.91 | 0.82 | −0.10 | 0.84 | 0.71 | −0.13 | 0.63 | 0.43 | −0.20 |
| Unsupported | 0.03 | 0.04 | +0.01 | 0.00 | 0.00 | +0.00 | 0.95 | 1.00 | +0.05 |
| Cost $ | 0.028 | 0.045 | +0.017 | 0.045 | 0.096 | +0.051 | 0.015 | 0.039 | +0.023 |
| Seconds | 283 | 471 | +189 | 501 | 1071 | +569 | 186 | 425 | +240 |

