# Gold standard

Made by `python -m src.build_gold` from `data/gold/adjudicated/`; do not edit by hand.

## Provenance

- Commit: `69970b1`
- `gold.json`: 224 records, sha256 `b9e9a618232570f2…`
- Midterm gold kept as `gold_midterm.json` (sha256 `772d535251e6ba43…`)
- Splits from `config.yaml`; excluded: DenverCityCouncil_06152020_20-0488

## 1. Dataset

Words are transcript words without speaker labels. A record is one version of a commitment; a revision is a record with `revision_of` set.

| Scope | Files | Meetings | Words | Records | Commitments | Records / 1k words | Revisions | Cross-meeting | Revised commitments | Longest chain |
|---|---|---|---|---|---|---|---|---|---|---|
| DEV MeetingBank | 5 | 5 | 11,408 | 38 | 38 | 3.33 | 0 | 0 | 0 | 1 |
| DEV AMI | 1 | 4 | 14,390 | 49 | 31 | 3.41 | 18 | 17 | 15 | 4 |
| TEST MeetingBank | 7 | 7 | 9,700 | 28 | 23 | 2.89 | 5 | 0 | 3 | 3 |
| TEST AMI | 2 | 8 | 37,303 | 109 | 70 | 2.92 | 39 | 31 | 29 | 4 |
| DEV total | 6 | 9 | 25,798 | 87 | 69 | 3.37 | 18 | 17 | 15 | 4 |
| TEST total | 9 | 15 | 47,003 | 137 | 93 | 2.91 | 44 | 31 | 32 | 4 |
| All MeetingBank | 12 | 12 | 21,108 | 66 | 61 | 3.13 | 5 | 0 | 3 | 3 |
| All AMI | 3 | 12 | 51,693 | 158 | 101 | 3.06 | 57 | 48 | 44 | 4 |
| All | 15 | 24 | 72,801 | 224 | 162 | 3.08 | 62 | 48 | 47 | 4 |

Meetings with no records: none.

## 2. Labels

| Label | MeetingBank | AMI | All |
|---|---|---|---|
| force: suggestion | 39 (59%) | 15 (9%) | 54 (24%) |
| force: intention | 7 (11%) | 54 (34%) | 61 (27%) |
| force: conditional_promise | 3 (5%) | 5 (3%) | 8 (4%) |
| force: firm_commitment | 17 (26%) | 84 (53%) | 101 (45%) |
| status: proposed | 32 (48%) | 10 (6%) | 42 (19%) |
| status: active | 24 (36%) | 33 (21%) | 57 (25%) |
| status: revised | 5 (8%) | 57 (36%) | 62 (28%) |
| status: completed | 5 (8%) | 56 (35%) | 61 (27%) |
| status: cancelled | 0 (0%) | 2 (1%) | 2 (1%) |
| status: uncertain | 0 (0%) | 0 (0%) | 0 (0%) |
| owner: person_or_role | 32 (48%) | 11 (7%) | 43 (19%) |
| owner: ami_role | 0 (0%) | 87 (55%) | 87 (39%) |
| owner: team | 0 (0%) | 57 (36%) | 57 (25%) |
| owner: unknown | 34 (52%) | 3 (2%) | 37 (17%) |
| uncertainty true | 15 (23%) | 1 (1%) | 16 (7%) |
| deadline set | 16 (24%) | 26 (16%) | 42 (19%) |
| condition set | 5 (8%) | 7 (4%) | 12 (5%) |
| evidence spans / record | 1.38 | 2.47 | 2.15 |

Owner categories: `person_or_role` = a named person, role or body; `ami_role` = one or more AMI roles; `team` = `Team`; `unknown`.

## 3. Gold vs. the first passes

Each annotator's first pass (tag `first-pass`) is paired with the gold, meeting by meeting, using the scoring matcher. Only the gold meetings are counted. This is not an independent human ceiling: the gold was built from these passes.

| Scope | Annotator | Records | Gold | Matched | F1 vs gold | Same force | Same status | Same owner |
|---|---|---|---|---|---|---|---|---|
| MeetingBank | annotator_a | 59 | 66 | 58 | 0.928 | 0.966 | 1.0 | 0.948 |
| MeetingBank | annotator_b | 23 | 66 | 22 | 0.494 | 0.818 | 0.864 | 0.5 |
| AMI | annotator_a | 171 | 158 | 144 | 0.875 | 0.924 | 0.847 | 0.958 |
| AMI | annotator_b | 118 | 158 | 100 | 0.725 | 0.91 | 0.97 | 0.88 |
| All | annotator_a | 230 | 224 | 202 | 0.89 | 0.936 | 0.891 | 0.955 |
| All | annotator_b | 141 | 224 | 122 | 0.668 | 0.893 | 0.951 | 0.811 |

Gold records found in both first passes: 104 (46%); in neither (added or rewritten during adjudication): 4 (2%).

## 4. Per file

| Split | Corpus | File | Meetings | Words | Records | Revisions |
|---|---|---|---|---|---|---|
| DEV | meetingbank | `DenverCityCouncil_06192017_17-0498` | 1 | 2,393 | 1 | 0 |
| DEV | meetingbank | `DenverCityCouncil_07082019_19-0296` | 1 | 290 | 1 | 0 |
| DEV | meetingbank | `DenverCityCouncil_11302015_15-0868` | 1 | 957 | 6 | 0 |
| DEV | meetingbank | `KingCountyCC_07012019_2019-0245` | 1 | 5,260 | 20 | 0 |
| DEV | meetingbank | `LongBeachCC_05172022_22-0515` | 1 | 2,508 | 10 | 0 |
| DEV | ami | `ES2010` | 4 | 14,390 | 49 | 18 |
| TEST | meetingbank | `AlamedaCC_07072015_2015-1793` | 1 | 1,428 | 6 | 2 |
| TEST | meetingbank | `AlamedaCC_12032019_2019-7447` | 1 | 1,093 | 4 | 2 |
| TEST | meetingbank | `AlamedaCC_12202016_2016-3633` | 1 | 1,159 | 5 | 0 |
| TEST | meetingbank | `DenverCityCouncil_03292022_22-0278` | 1 | 1,127 | 5 | 0 |
| TEST | meetingbank | `DenverCityCouncil_04062020_20-0262` | 1 | 1,020 | 1 | 0 |
| TEST | meetingbank | `KingCountyCC_07202022_2022-0197` | 1 | 2,557 | 5 | 1 |
| TEST | meetingbank | `SeattleCityCouncil_09242018_Res 31841` | 1 | 1,316 | 2 | 0 |
| TEST | ami | `ES2006` | 4 | 21,337 | 68 | 24 |
| TEST | ami | `ES2007` | 4 | 15,966 | 41 | 15 |

## Notes for the paper

- Adjudication: \* *to confirm with the annotators.* The first passes disagreed mostly because the rules did not cover enough cases. After comparing their annotations, the annotators agreed on more rules together (now in `data/gold/README.md`) and revised the labels to follow them.
- DenverCityCouncil_06152020_20-0488 was labeled by both annotators (it counts in `results/agreement/`) but was not adjudicated, so it is not in the gold.
- Agreement numbers are in `results/agreement/report.md` (first pass, 25 meetings).
