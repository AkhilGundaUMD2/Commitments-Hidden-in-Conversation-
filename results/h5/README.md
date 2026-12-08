# H5: human check of `match2`

`match2` decides whether a system's record and a gold record are the same commitment using only
owner + action + object (no evidence). It was calibrated on the annotators' first passes; H5
checks it on system output, on the pairs where it is least sure (score within 0.1 of the
threshold 0.6). Made by `python -m src.h5 build results/dev_final/systems.json` from the final DEV
runs of all three systems (119 pairs, duplicates removed, shuffled; seed 0).

## How to fill it in (about 30–40 minutes)

Open `worksheet.csv` (Excel is fine; keep it as CSV). For each row, read the system's record
(`pred_*`) and the gold record (`gold_*`), with their evidence, and write in `same_commitment`:

- `y`: they describe the **same task** (same thing to be done, by a compatible owner), even if
  worded differently, and even if status, force or deadline differ.
- `n`: different tasks, or only the same topic.

The matcher's score and decision are deliberately not shown (they are in `key.csv`; don't open
it until you are done). Leave a row blank if you can't tell; blank rows are skipped, so partial
answers work too. Then run `python -m src.h5 score` → `report.md`.

## Files

| File | Contents |
|---|---|
| `worksheet.csv` | what the person sees: both records and their evidence; `same_commitment` to fill in |
| `key.csv` | per row: match2 score, both matchers' decisions, the runs the pair came from |
| `spec.json` | which run spec the worksheet was built from |
| `report.md` | after scoring: how often each matcher agrees with the person |
