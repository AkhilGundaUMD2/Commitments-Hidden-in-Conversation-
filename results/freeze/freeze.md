# Freeze record (before TEST)

Made by `python -m src.freeze write`. Every TEST run must match this; check one with `python -m src.freeze check runs/<run>`. The frozen code is the commit that adds `freeze.json`; for TEST runs the check also confirms, from the git commit each run records, that `src/`, `config.yaml` and the gold were the frozen ones.

- Frozen on: 2026-12-08 06:33
- Model: `openrouter/openai/gpt-6-luna`, reasoning effort `high`, max_tokens 100000, seed 0, temperature None
- Gold: `data/gold/gold.json`, sha256 `b9e9a618232570f2...`
- TEST: AlamedaCC_07072015_2015-1793, AlamedaCC_12032019_2019-7447, AlamedaCC_12202016_2016-3633, DenverCityCouncil_03292022_22-0278, DenverCityCouncil_04062020_20-0262, KingCountyCC_07202022_2022-0197, SeattleCityCouncil_09242018_Res 31841, ES2006, ES2007

| System | Prompt(s) | Prompt fingerprint | Other settings |
|---|---|---|---|
| direct | `direct_v7` | `23943880b0e2f34d` | – |
| summarize | `direct_v7`, `summary_v1` | `81f55e4caf119ff0` | – |
| tracker | `tracker_v4` | `0288a4f86a09f989` | tracker_window_words 1000, tracker_context_words 200 |

Scoring: grounding_threshold 90, match_threshold 0.6, evidence_weight 0.6, text_threshold 80, match2_threshold 0.6, match2_owner_weight 0.2.
