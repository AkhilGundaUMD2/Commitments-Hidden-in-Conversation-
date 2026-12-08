# match2 calibration

Made by `python -m src.calibrate_match2`; do not edit by hand.

match2 pairs records by owner + action + object and ignores evidence (see `src/match2.py`). Its settings were chosen on human data before any system output was seen: the two annotators' first passes (tag `first-pass`), paired meeting by meeting with the evidence matcher (`src.match`, threshold 0.6, evidence weight 0.6), are the reference. Both annotators quote the transcript verbatim, so evidence pairing is reliable there. For each setting we measure how well match2 reproduces those pairs.

Reference: 25 meetings, 109 pairs.

## Chosen setting

**owner weight 0.2, threshold 0.6**: pair precision 0.879, recall 0.862, F1 0.87 (MeetingBank F1 0.769, AMI F1 0.884).

## Inter-annotator record F1 under each matcher (robustness check)

| Matcher | All | MeetingBank | AMI |
|---|---|---|---|
| evidence (`src.match`) | 0.574 | 0.33 | 0.651 |
| content (`match2`, chosen setting) | 0.563 | 0.242 | 0.664 |

## Grid (pair F1 against the reference, all meetings)

| owner weight \ threshold | 0.5 | 0.55 | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.85 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|
| 0.2 | 0.867 | 0.870 | **0.870** | 0.846 | 0.832 | 0.814 | 0.785 | 0.765 | 0.721 |
| 0.3 | 0.831 | 0.852 | 0.869 | 0.868 | 0.832 | 0.828 | 0.794 | 0.772 | 0.736 |
| 0.4 | 0.779 | 0.779 | 0.791 | 0.815 | 0.829 | 0.796 | 0.790 | 0.768 | 0.740 |
| 0.5 | 0.809 | 0.803 | 0.803 | 0.818 | 0.848 | 0.867 | 0.836 | 0.804 | 0.776 |

Precision and recall per setting and per corpus are in `grid.csv`.

## Caveats

- The reference is itself automatic. Pairs that score 0.6-0.7 under the evidence matcher are sometimes two different commitments (see `results/agreement/report.md`).
- The setting was not re-checked by people on system output (decided Dec 8): it was frozen before TEST as set here, and the paper reports both matchers.
