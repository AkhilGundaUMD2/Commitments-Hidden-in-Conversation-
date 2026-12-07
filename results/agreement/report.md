# Inter-annotator agreement: first pass

Two annotators (A, B) labeled all 25 meetings (13 MeetingBank, 12 AMI in 3 series) independently. These numbers compare their first passes, before adjudication.

## Provenance

- Generated 2026-12-06 18:45 with `python -m src.agreement `
- First pass: tag `first-pass` = commit `a84afc6`; annotation files identical to the tag: **True**
- Code at commit `a84afc6` (plus any uncommitted changes)
- Matching: same matcher as system scoring (`src/match.py`): pair score = 0.6 × evidence similarity + 0.4 × action/object similarity, one-to-one per meeting, threshold 0.6
- Text fields (action, object, deadline, condition) agree if fuzzy token-set similarity ≥ 80 (both empty also agrees); evidence cleaned with `src.ami.clean` first
- 95% CIs: bootstrap over meetings, 2000 resamples, seed 0

## 1. Record-level agreement (did both annotators find the same commitments?)

F1 = 2 × matched / (records A + records B). It is symmetric and needs no count of non-commitments, which is why it is used instead of κ for span-style annotation (Hripcsak & Rothschild, 2005). Coverage A = share of A's records that B also has.

|  | meetings | A | B | matched | F1 micro [95% CI] | F1 macro | coverage A | coverage B |
|---|---|---|---|---|---|---|---|---|
| Overall | 25 | 237 | 143 | 109 | 0.574 [0.464, 0.671] | 0.460 | 0.460 | 0.762 |
| MeetingBank | 13 | 66 | 25 | 15 | 0.330 [0.164, 0.553] | 0.303 | 0.227 | 0.600 |
| AMI | 12 | 171 | 118 | 94 | 0.651 [0.561, 0.750] | 0.630 | 0.550 | 0.797 |

**Sensitivity to the match threshold** (F1 micro):

| threshold | Overall | MeetingBank | AMI |
|---|---|---|---|
| 0.500 | 0.642 | 0.418 | 0.713 |
| 0.600 | 0.574 | 0.330 | 0.651 |
| 0.700 | 0.542 | 0.330 | 0.609 |
| 0.800 | 0.479 | 0.220 | 0.561 |

## 2. Field agreement on matched pairs

Percent agreement, and Cohen's κ for the categorical fields.

|  | Overall | MeetingBank | AMI |
|---|---|---|---|
| matched pairs | 109 | 15 | 94 |
| force | 0.835 (κ 0.696 [0.520, 0.811]) | 0.600 (κ 0.427 [0.085, 0.605]) | 0.872 (κ 0.747 [0.533, 0.877]) |
| status | 0.807 (κ 0.722 [0.555, 0.859]) | 0.800 (κ 0.489 [-0.098, 0.844]) | 0.809 (κ 0.720 [0.539, 0.871]) |
| uncertainty | 0.725 (κ -0.042 [-0.140, 0.106]) | 0.733 (κ 0.189 [0.000, 0.588]) | 0.723 (κ -0.060 [-0.106, 0.000]) |
| owner (exact) | 0.807 | 0.467 | 0.862 |
| owner (relaxed) | 0.899 | 0.533 | 0.957 |
| owner token F1 | 0.859 | 0.467 | 0.922 |
| action | 0.725 | 0.600 | 0.745 |
| object | 0.716 | 0.467 | 0.755 |
| action + object | 0.725 | 0.333 | 0.787 |
| deadline | 0.853 | 0.667 | 0.883 |
| condition | 0.936 | 0.933 | 0.936 |
| evidence token F1 | 0.735 | 0.669 | 0.745 |

Other κ values (presence/category agreement on matched pairs):

|  | Overall | MeetingBank | AMI |
|---|---|---|---|
| owner category (person/role, AMI role, team, unknown) | 0.702 | 0.000 | 0.638 |
| deadline given or not | 0.691 | 0.324 | 0.756 |
| condition given or not | 0.548 | 1.000 | 0.475 |
| record is a revision or not | 0.870 | 1.000 | 0.858 |

Owner (relaxed): equal after dropping titles and case, one name contains the other ("Lisa" / "Lisa Gallegos"), or spelling similarity ≥ 90 ("Desai" / "Desair").

## 3. Revisions

|  | links A | links B | same link | link F1 | cross-meeting A | cross-meeting B |
|---|---|---|---|---|---|---|
| Overall | 52 | 52 | 25 | 0.481 | 40 | 48 |
| MeetingBank | 6 | 1 | 1 | 0.286 | 0 | 0 |
| AMI | 46 | 51 | 24 | 0.495 | 40 | 48 |

A link counts as the same when both revision records are matched to each other and the records they revise are matched to each other.

## 4. Confusion matrices (overall, matched pairs; rows = A, columns = B)

**Force**

| A \ B | B: suggestion | B: intention | B: conditional_promise | B: firm_commitment |
|---|---|---|---|---|
| **A: suggestion** | 6 | 1 | 0 | 1 |
| **A: intention** | 3 | 20 | 0 | 3 |
| **A: conditional_promise** | 0 | 1 | 3 | 6 |
| **A: firm_commitment** | 0 | 3 | 0 | 62 |

**Status**

| A \ B | B: proposed | B: active | B: revised | B: completed | B: cancelled | B: uncertain |
|---|---|---|---|---|---|---|
| **A: proposed** | 3 | 1 | 1 | 0 | 0 | 0 |
| **A: active** | 2 | 28 | 15 | 0 | 0 | 0 |
| **A: revised** | 0 | 1 | 32 | 0 | 0 | 0 |
| **A: completed** | 0 | 1 | 0 | 25 | 0 | 0 |
| **A: cancelled** | 0 | 0 | 0 | 0 | 0 | 0 |
| **A: uncertain** | 0 | 0 | 0 | 0 | 0 | 0 |

**Uncertainty**

| A \ B | B: false | B: true |
|---|---|---|
| **A: false** | 78 | 6 |
| **A: true** | 24 | 1 |

**Owner category**

| A \ B | B: person_or_role | B: ami_role | B: team | B: unknown |
|---|---|---|---|---|
| **A: person_or_role** | 11 | 9 | 1 | 0 |
| **A: ami_role** | 0 | 69 | 0 | 0 |
| **A: team** | 0 | 1 | 13 | 0 |
| **A: unknown** | 4 | 1 | 0 | 0 |

**Deadline given**

| A \ B | B: false | B: true |
|---|---|---|
| **A: false** | 65 | 9 |
| **A: true** | 6 | 29 |

## 5. Each annotator's labels

|  | Overall A | Overall B | MeetingBank A | MeetingBank B | AMI A | AMI B |
|---|---|---|---|---|---|---|
| meetings | 25 | 25 | 13 | 13 | 12 | 12 |
| records | 237 | 143 | 66 | 25 | 171 | 118 |
| commitments (distinct IDs) | 184 | 91 | 60 | 24 | 124 | 67 |
| revision records | 54 | 52 | 6 | 1 | 48 | 51 |
| commitments revised | 42 | 47 | 4 | 1 | 38 | 46 |
| max versions of one commitment | 4 | 3 | 3 | 2 | 4 | 3 |
| records per meeting | 9.480 | 5.720 | 5.077 | 1.923 | 14.250 | 9.833 |
| uncertainty = true | 0.194 | 0.070 | 0.197 | 0.240 | 0.193 | 0.034 |
| has deadline | 0.257 | 0.357 | 0.318 | 0.360 | 0.234 | 0.356 |
| has condition | 0.076 | 0.028 | 0.091 | 0.040 | 0.070 | 0.025 |
| evidence spans per record | 2.266 | 1.699 | 1.303 | 2.120 | 2.637 | 1.610 |
| evidence words per record | 32.768 | 25.462 | 26.545 | 34.960 | 35.170 | 23.449 |

**Force distribution** (records)

|  | Overall A | Overall B | MeetingBank A | MeetingBank B | AMI A | AMI B |
|---|---|---|---|---|---|---|
| suggestion | 61 | 11 | 44 | 4 | 17 | 7 |
| intention | 66 | 31 | 7 | 5 | 59 | 26 |
| conditional_promise | 13 | 3 | 3 | 1 | 10 | 2 |
| firm_commitment | 97 | 98 | 12 | 15 | 85 | 83 |

**Status distribution** (records)

|  | Overall A | Overall B | MeetingBank A | MeetingBank B | AMI A | AMI B |
|---|---|---|---|---|---|---|
| proposed | 41 | 6 | 35 | 3 | 6 | 3 |
| active | 76 | 42 | 19 | 21 | 57 | 21 |
| revised | 54 | 52 | 6 | 1 | 48 | 51 |
| completed | 63 | 43 | 6 | 0 | 57 | 43 |
| cancelled | 2 | 0 | 0 | 0 | 2 | 0 |
| uncertain | 1 | 0 | 0 | 0 | 1 | 0 |

**Owner category distribution** (records)

|  | Overall A | Overall B | MeetingBank A | MeetingBank B | AMI A | AMI B |
|---|---|---|---|---|---|---|
| person_or_role | 48 | 25 | 32 | 25 | 16 | 0 |
| ami_role | 88 | 102 | 0 | 0 | 88 | 102 |
| team | 65 | 16 | 0 | 0 | 65 | 16 |
| unknown | 36 | 0 | 34 | 0 | 2 | 0 |

## 6. Per file

κ on a single file rests on few pairs; read it with the pair count.

| file | corpus | A | B | matched | F1 | force agree | force κ | status agree | status κ | owner agree (relaxed) | link F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AlamedaCC_07072015_2015-1793 | meetingbank | 6 | 1 | 0 | 0.000 | – | – | – | – | – | 0.000 |
| AlamedaCC_12032019_2019-7447 | meetingbank | 4 | 1 | 0 | 0.000 | – | – | – | – | – | 0.000 |
| AlamedaCC_12202016_2016-3633 | meetingbank | 5 | 1 | 1 | 0.333 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | – |
| DenverCityCouncil_03292022_22-0278 | meetingbank | 3 | 5 | 2 | 0.500 | 0.500 | 0.333 | 1.000 | – | 1.000 | – |
| DenverCityCouncil_04062020_20-0262 | meetingbank | 1 | 0 | 0 | 0.000 | – | – | – | – | – | – |
| DenverCityCouncil_06152020_20-0488 | meetingbank | 7 | 2 | 2 | 0.444 | 0.500 | 0.000 | 1.000 | – | 0.500 | 0.000 |
| DenverCityCouncil_06192017_17-0498 | meetingbank | 1 | 0 | 0 | 0.000 | – | – | – | – | – | – |
| DenverCityCouncil_07082019_19-0296 | meetingbank | 1 | 1 | 1 | 1.000 | 1.000 | – | 1.000 | – | 0.000 | – |
| DenverCityCouncil_11302015_15-0868 | meetingbank | 5 | 6 | 5 | 0.909 | 0.800 | 0.643 | 0.800 | 0.000 | 0.800 | – |
| KingCountyCC_07012019_2019-0245 | meetingbank | 20 | 2 | 2 | 0.182 | 0.500 | 0.000 | 1.000 | – | 0.000 | – |
| KingCountyCC_07202022_2022-0197 | meetingbank | 4 | 3 | 2 | 0.571 | 0.500 | 0.000 | 0.500 | 0.333 | 0.500 | 1.000 |
| LongBeachCC_05172022_22-0515 | meetingbank | 9 | 1 | 0 | 0.000 | – | – | – | – | – | – |
| SeattleCityCouncil_09242018_Res 31841 | meetingbank | 0 | 2 | 0 | 0.000 | – | – | – | – | – | – |
| ES2006 | ami | 67 | 58 | 45 | 0.720 | 0.933 | 0.879 | 0.778 | 0.681 | 0.933 | 0.439 |
| ES2007 | ami | 48 | 29 | 22 | 0.571 | 0.773 | 0.577 | 0.727 | 0.614 | 0.955 | 0.476 |
| ES2010 | ami | 56 | 31 | 27 | 0.621 | 0.852 | 0.597 | 0.926 | 0.874 | 1.000 | 0.571 |

## 7. Per meeting

| meeting | A | B | matched | F1 | force agree | status agree |
|---|---|---|---|---|---|---|
| AlamedaCC_07072015_2015-1793 | 6 | 1 | 0 | 0.000 | – | – |
| AlamedaCC_12032019_2019-7447 | 4 | 1 | 0 | 0.000 | – | – |
| AlamedaCC_12202016_2016-3633 | 5 | 1 | 1 | 0.333 | 0.000 | 0.000 |
| DenverCityCouncil_03292022_22-0278 | 3 | 5 | 2 | 0.500 | 0.500 | 1.000 |
| DenverCityCouncil_04062020_20-0262 | 1 | 0 | 0 | 0.000 | – | – |
| DenverCityCouncil_06152020_20-0488 | 7 | 2 | 2 | 0.444 | 0.500 | 1.000 |
| DenverCityCouncil_06192017_17-0498 | 1 | 0 | 0 | 0.000 | – | – |
| DenverCityCouncil_07082019_19-0296 | 1 | 1 | 1 | 1.000 | 1.000 | 1.000 |
| DenverCityCouncil_11302015_15-0868 | 5 | 6 | 5 | 0.909 | 0.800 | 0.800 |
| KingCountyCC_07012019_2019-0245 | 20 | 2 | 2 | 0.182 | 0.500 | 1.000 |
| KingCountyCC_07202022_2022-0197 | 4 | 3 | 2 | 0.571 | 0.500 | 0.500 |
| LongBeachCC_05172022_22-0515 | 9 | 1 | 0 | 0.000 | – | – |
| SeattleCityCouncil_09242018_Res 31841 | 0 | 2 | 0 | 0.000 | – | – |
| ES2006a | 15 | 15 | 15 | 1.000 | 1.000 | 0.600 |
| ES2006b | 22 | 23 | 16 | 0.711 | 0.875 | 0.875 |
| ES2006c | 14 | 11 | 9 | 0.720 | 1.000 | 0.778 |
| ES2006d | 16 | 9 | 5 | 0.400 | 0.800 | 1.000 |
| ES2007a | 12 | 3 | 3 | 0.400 | 1.000 | 0.000 |
| ES2007b | 16 | 9 | 6 | 0.480 | 0.833 | 0.500 |
| ES2007c | 10 | 8 | 6 | 0.667 | 0.667 | 1.000 |
| ES2007d | 10 | 9 | 7 | 0.737 | 0.714 | 1.000 |
| ES2010a | 9 | 3 | 3 | 0.500 | 1.000 | 0.667 |
| ES2010b | 18 | 10 | 9 | 0.643 | 0.778 | 0.889 |
| ES2010c | 18 | 10 | 8 | 0.571 | 0.875 | 1.000 |
| ES2010d | 11 | 8 | 7 | 0.737 | 0.857 | 1.000 |

## 8. Notes for the paper

- Report these first-pass numbers as they are; gold is the adjudicated version.
- Calibration was skipped, and the labeling rules are finalized after adjudication, so agreement on deadline and uncertainty reflects rules that were still open.
- Format problems (fixed during adjudication): A 5, B 0; see `format_report.md`.
- Cite: Cohen (1960) for κ; Hripcsak & Rothschild (2005) for F1 as an agreement measure.
