# TEST: error analysis

Made by `python -m src.error_analysis` (offline; the 9 TEST runs re-scored in memory, run folders unchanged). Categories are the ones the midterm report named. The annotators' first passes (tag `first-pass`, read only) separate genuine ambiguity from extraction failure. Counts are per run (the 3 runs' total / 3) unless marked. Matcher: `match` unless marked. Examples are drawn at random (seed 0), not chosen by hand. Every run re-scored here reproduces the pair counts in its `metrics.json`.

## 1. TEST gold vs. the annotators' first passes

Of the 137 TEST gold records, 68 were in both annotators' first passes, 65 in one, 4 in neither (written during adjudication). 37 first-pass records (both annotators together) match no gold record: the adjudication dropped or merged them.

## 2. Missed gold records (false negatives)

Miss rate = share of the gold records in that row that the system did not find, averaged over its 3 runs. Rows by the record's agreement in the first passes, status, force, corpus and owner.

**Under `match`**

| By | Value | Gold records | direct miss rate | tracker miss rate | summarize miss rate |
|---|---|---|---|---|---|
| first passes | added in adjudication | 4 | 0.67 | 0.17 | 0.75 |
| first passes | agreed (both annotators) | 68 | 0.28 | 0.24 | 0.69 |
| first passes | one annotator | 65 | 0.62 | 0.45 | 0.87 |
| status | active | 36 | 0.40 | 0.27 | 0.76 |
| status | cancelled | 1 | 1.00 | 0.33 | 1.00 |
| status | completed | 39 | 0.40 | 0.38 | 0.91 |
| status | proposed | 17 | 0.63 | 0.47 | 0.78 |
| status | revised | 44 | 0.46 | 0.30 | 0.66 |
| force | conditional_promise | 7 | 0.67 | 0.38 | 0.76 |
| force | firm_commitment | 67 | 0.36 | 0.24 | 0.74 |
| force | intention | 34 | 0.43 | 0.35 | 0.85 |
| force | suggestion | 29 | 0.64 | 0.53 | 0.78 |
| corpus | AMI | 109 | 0.47 | 0.31 | 0.79 |
| corpus | MeetingBank | 28 | 0.39 | 0.45 | 0.73 |
| owner | ami_role | 64 | 0.38 | 0.24 | 0.77 |
| owner | person_or_role | 29 | 0.32 | 0.31 | 0.75 |
| owner | team | 33 | 0.64 | 0.48 | 0.83 |
| owner | unknown | 11 | 0.70 | 0.52 | 0.73 |
| version | first version | 93 | 0.48 | 0.32 | 0.75 |
| version | later version (has revision_of) | 44 | 0.39 | 0.37 | 0.83 |
| **all** |  | 137 | 0.45 (62 missed) | 0.34 (46 missed) | 0.77 (106 missed) |

**Under `match2`**

| By | Value | Gold records | direct miss rate | tracker miss rate | summarize miss rate |
|---|---|---|---|---|---|
| first passes | added in adjudication | 4 | 0.75 | 0.42 | 0.75 |
| first passes | agreed (both annotators) | 68 | 0.33 | 0.28 | 0.59 |
| first passes | one annotator | 65 | 0.66 | 0.56 | 0.82 |
| status | active | 36 | 0.51 | 0.34 | 0.64 |
| status | cancelled | 1 | 1.00 | 1.00 | 1.00 |
| status | completed | 39 | 0.41 | 0.46 | 0.83 |
| status | proposed | 17 | 0.75 | 0.71 | 0.71 |
| status | revised | 44 | 0.47 | 0.33 | 0.63 |
| force | conditional_promise | 7 | 0.71 | 0.38 | 0.81 |
| force | firm_commitment | 67 | 0.41 | 0.30 | 0.65 |
| force | intention | 34 | 0.46 | 0.43 | 0.77 |
| force | suggestion | 29 | 0.70 | 0.69 | 0.71 |
| corpus | AMI | 109 | 0.49 | 0.38 | 0.70 |
| corpus | MeetingBank | 28 | 0.54 | 0.60 | 0.70 |
| owner | ami_role | 64 | 0.38 | 0.30 | 0.67 |
| owner | person_or_role | 29 | 0.49 | 0.47 | 0.70 |
| owner | team | 33 | 0.67 | 0.51 | 0.76 |
| owner | unknown | 11 | 0.76 | 0.76 | 0.70 |
| version | first version | 93 | 0.49 | 0.39 | 0.69 |
| version | later version (has revision_of) | 44 | 0.52 | 0.49 | 0.73 |
| **all** |  | 137 | 0.50 (69 missed) | 0.42 (58 missed) | 0.70 (96 missed) |

## 3. Extra predictions (false positives)

Per run: number of predictions that match no gold record, and what they are.

**Under `match`**

| Kind of extra prediction | direct | tracker | summarize |
|---|---|---|---|
| contested (an annotator had it; adjudication dropped it) | 3.0 (0.07) | 1.3 (0.02) | 3.0 (0.04) |
| duplicate of a found record | 15.0 (0.34) | 22.0 (0.37) | 4.0 (0.06) |
| near miss (score 0.4–0.6) | 24.3 (0.55) | 34.7 (0.59) | 60.0 (0.89) |
| no counterpart | 1.7 (0.04) | 1.0 (0.02) | 0.7 (0.01) |
| **all extra predictions** | 44.0 | 59.0 | 67.7 |
| of which predicted suggestion | 14.7 | 14.0 | 13.7 |
| of which predicted intention | 16.0 | 31.0 | 14.7 |
| of which predicted conditional_promise | 0.0 | 0.3 | 1.0 |
| of which predicted firm_commitment | 13.3 | 13.7 | 38.3 |

**Under `match2`**

| Kind of extra prediction | direct | tracker | summarize |
|---|---|---|---|
| contested (an annotator had it; adjudication dropped it) | 2.0 (0.04) | 2.3 (0.03) | 2.0 (0.03) |
| duplicate of a found record | 14.7 (0.29) | 25.7 (0.36) | 4.3 (0.08) |
| lost in the one-to-one assignment | 0.3 (0.01) | 0.0 (0.00) | 1.0 (0.02) |
| near miss (score 0.4–0.6) | 26.7 (0.53) | 34.7 (0.49) | 38.7 (0.67) |
| no counterpart | 7.0 (0.14) | 8.0 (0.11) | 11.3 (0.20) |
| **all extra predictions** | 50.7 | 70.7 | 57.3 |
| of which predicted suggestion | 17.0 | 17.7 | 13.7 |
| of which predicted intention | 17.7 | 36.0 | 13.3 |
| of which predicted conditional_promise | 0.0 | 1.0 | 1.0 |
| of which predicted firm_commitment | 16.0 | 16.0 | 29.3 |

## 4. Errors on matched pairs

Counts summed over the 3 runs (`match` pairs). Force errors: see the confusion matrix in `analysis.md` §3.

**Owner errors** (most common kinds; categories: named person or role, AMI role, team, unknown)

| System | Kind (gold → predicted) | Pairs, 3 runs |
|---|---|---|
| direct | gold person_or_role, predicted unknown | 10 |
| direct | AMI participant's name instead of the role | 10 |
| direct | wrong named owner | 9 |
| direct | gold ami_role, predicted team | 7 |
| direct | gold unknown, predicted person_or_role | 6 |
| direct | gold team, predicted ami_role | 4 |
| tracker | AMI participant's name instead of the role | 37 |
| tracker | wrong named owner | 10 |
| tracker | gold ami_role, predicted team | 10 |
| tracker | gold person_or_role, predicted unknown | 8 |
| tracker | gold team, predicted ami_role | 5 |
| tracker | gold unknown, predicted person_or_role | 4 |
| summarize | wrong named owner | 9 |
| summarize | gold unknown, predicted person_or_role | 7 |
| summarize | gold ami_role, predicted team | 5 |
| summarize | gold person_or_role, predicted unknown | 2 |
| summarize | gold team, predicted ami_role | 2 |
| summarize | AMI participant's name instead of the role | 2 |

**Status errors** (most common, gold → predicted)

| System | Gold → predicted | Pairs, 3 runs |
|---|---|---|
| direct | completed → revised | 14 |
| direct | revised → active | 6 |
| direct | proposed → revised | 6 |
| direct | active → proposed | 4 |
| direct | active → completed | 3 |
| tracker | revised → active | 21 |
| tracker | completed → revised | 12 |
| tracker | revised → proposed | 7 |
| tracker | active → revised | 7 |
| tracker | active → completed | 7 |
| summarize | revised → active | 29 |
| summarize | active → revised | 5 |
| summarize | proposed → active | 4 |
| summarize | proposed → revised | 3 |
| summarize | completed → proposed | 3 |

## 5. Owner errors that are a naming convention (sensitivity check)

The gold names AMI owners by role (`data/gold/README.md`). The prompts say to use a person's name when one is said and the role when there is none. In ES2006 and ES2007 the participants say their names, so systems sometimes write the name ("Maarika", "Interface Designer Maarika") where the gold has the role ("User Interface"): the right person under the other convention. Each name is mapped to the role label of the speaker who says it in the transcript:

| Series | Name | Role | Meeting | Line |
|---|---|---|---|---|
| ES2006 | Cat | Marketing | ES2006a | Marketing: So, my name's Cat and I'm really not very good at this whole drawing malarkey |
| ES2006 | Maarika | User Interface | ES2006a | User Interface: Okay. Um so my name is Maarika. Where's the pen? Okay. |
| ES2006 | Gaurav | Industrial Designer | ES2006a | Industrial Designer: and let the drawing stay. 'Kay um my name is Gaurav. Um my favourite animal one of my favourite ani |
| ES2006 | Jen | Project Manager | ES2006a | Project Manager: I'm Jen. |
| ES2007 | Catherine | Industrial Designer | ES2007b | Industrial Designer: I'm Catherine with a C_. C_A_T_H_ E_R_ I_N_E_. |
| ES2007 | Gabriel | User Interface | ES2007b | User Interface: Uh Gabriel. |

**Named-owner accuracy** (mean of 3 runs), frozen scoring vs. names mapped to roles:

| Matcher | System | Frozen scoring | Names mapped to roles |
|---|---|---|---|
| `match` | direct | 0.80 | 0.85 |
| `match` | tracker | 0.66 | 0.83 |
| `match` | summarize | 0.72 | 0.73 |
| `match2` | direct | 0.89 | 0.93 |
| `match2` | tracker | 0.74 | 0.89 |
| `match2` | summarize | 0.85 | 0.86 |

**Hypothesis-(i) named-owner test, redone** (same method as `analysis.md` §7: gold records both systems matched, bootstrap over meetings; the frozen rows reproduce it). The mapped rows are a check made after TEST: they show how much of the frozen result is the naming convention, and are not counted as test results.

| Difference | Owner scoring | `match` | `match2` | Verdict |
|---|---|---|---|---|
| tracker − direct | frozen scoring | 0.65 vs 0.80, -0.154 [-0.300, -0.034] (n=76) | 0.72 vs 0.87, -0.152 [-0.309, -0.018] (n=69) | direct better |
| tracker − direct | names mapped to roles | 0.84 vs 0.87, -0.033 [-0.100, +0.012] (n=76) | 0.90 vs 0.93, -0.029 [-0.100, +0.039] (n=69) | post hoc: no difference detected |
| tracker − summarize-then-extract | frozen scoring | 0.74 vs 0.65, +0.088 [-0.129, +0.280] (n=34) | 0.80 vs 0.80, +0.000 [-0.191, +0.167] (n=44) | no difference detected |
| tracker − summarize-then-extract | names mapped to roles | 0.92 vs 0.65, +0.270 [+0.105, +0.410] (n=34) | 0.93 vs 0.81, +0.125 [+0.014, +0.250] (n=44) | post hoc: tracker better |

## 6. Revision-link errors

Each gold revision link (old version → new version), per run: found, or why not. Then the system's wrong links. `match` pairs.

| Per run | direct | tracker | summarize |
|---|---|---|---|
| gold link: found | 12.7 | 12.0 | 2.0 |
| gold link: new version missed | 17.3 | 16.3 | 36.3 |
| gold link: old version missed | 10.7 | 7.3 | 5.0 |
| gold link: both found, not linked | 1.3 | 3.0 | 0.7 |
| gold link: both found, linked to another record | 2.0 | 5.3 | 0.0 |
| wrong predicted link: an end matches no gold record | 22.3 | 27.0 | 14.0 |
| wrong predicted link: both ends match gold records the gold does not link | 5.0 | 5.3 | 2.0 |

## 7. Long input

Direct reads a whole document (a MeetingBank meeting or a 4-meeting AMI series) in one call; the tracker reads 1000-word windows. If direct under-extracts on long input, its recall should be lower on long documents, or fall in the later meetings of a series. Recall under `match`, pooled over 3 runs; predictions per run; words without speaker labels.

**Per document**, shortest first:

| Split | Document | Kind | Words | Gold | direct pred | direct recall | tracker pred | tracker recall |
|---|---|---|---|---|---|---|---|---|
| DEV | DenverCityCouncil_07082019_19-0296 | MeetingBank | 290 | 1 | 1.0 | 1.00 | 1.0 | 1.00 |
| DEV | DenverCityCouncil_11302015_15-0868 | MeetingBank | 957 | 6 | 5.0 | 0.83 | 4.0 | 0.67 |
| DEV | DenverCityCouncil_06192017_17-0498 | MeetingBank | 2393 | 1 | 2.7 | 0.00 | 2.0 | 0.00 |
| DEV | LongBeachCC_05172022_22-0515 | MeetingBank | 2508 | 10 | 9.3 | 0.60 | 9.7 | 0.67 |
| DEV | KingCountyCC_07012019_2019-0245 | MeetingBank | 5260 | 20 | 27.7 | 0.73 | 25.7 | 0.78 |
| DEV | ES2010 | AMI series | 14390 | 49 | 47.0 | 0.71 | 55.7 | 0.71 |
| TEST | DenverCityCouncil_04062020_20-0262 | MeetingBank | 1020 | 1 | 0.0 | 0.00 | 0.0 | 0.00 |
| TEST | AlamedaCC_12032019_2019-7447 | MeetingBank | 1093 | 4 | 2.3 | 0.50 | 1.3 | 0.25 |
| TEST | DenverCityCouncil_03292022_22-0278 | MeetingBank | 1127 | 5 | 4.7 | 0.87 | 5.7 | 0.93 |
| TEST | AlamedaCC_12202016_2016-3633 | MeetingBank | 1159 | 5 | 5.3 | 0.47 | 5.3 | 0.40 |
| TEST | SeattleCityCouncil_09242018_Res 31841 | MeetingBank | 1316 | 2 | 4.3 | 1.00 | 3.7 | 1.00 |
| TEST | AlamedaCC_07072015_2015-1793 | MeetingBank | 1428 | 6 | 6.0 | 0.50 | 5.7 | 0.44 |
| TEST | KingCountyCC_07202022_2022-0197 | MeetingBank | 2557 | 5 | 9.3 | 0.67 | 4.3 | 0.60 |
| TEST | ES2007 | AMI series | 15966 | 41 | 36.7 | 0.52 | 38.0 | 0.57 |
| TEST | ES2006 | AMI series | 21337 | 68 | 50.3 | 0.54 | 86.0 | 0.77 |

**Per meeting of each AMI series:**

| Split | Meeting | Words | Gold | direct pred | direct recall | tracker pred | tracker recall |
|---|---|---|---|---|---|---|---|
| DEV | ES2010a | 1470 | 7 | 5.7 | 0.71 | 6.0 | 0.71 |
| DEV | ES2010b | 4672 | 16 | 15.7 | 0.77 | 22.7 | 0.83 |
| DEV | ES2010c | 5357 | 17 | 11.3 | 0.57 | 18.0 | 0.67 |
| DEV | ES2010d | 2891 | 9 | 14.3 | 0.89 | 9.0 | 0.56 |
| TEST | ES2006a | 2776 | 11 | 6.3 | 0.52 | 9.0 | 0.76 |
| TEST | ES2006b | 6199 | 22 | 21.3 | 0.65 | 30.0 | 0.80 |
| TEST | ES2006c | 6338 | 14 | 10.3 | 0.55 | 22.0 | 0.74 |
| TEST | ES2006d | 6024 | 21 | 12.3 | 0.43 | 25.0 | 0.76 |
| TEST | ES2007a | 2565 | 10 | 5.7 | 0.37 | 6.7 | 0.53 |
| TEST | ES2007b | 4134 | 14 | 7.0 | 0.38 | 10.0 | 0.55 |
| TEST | ES2007c | 6079 | 8 | 16.0 | 0.83 | 13.3 | 0.62 |
| TEST | ES2007d | 3188 | 9 | 8.0 | 0.63 | 8.0 | 0.59 |

## 8. Examples (random, seed 0)

Format: owner | action object | force | status | deadline | "evidence". From direct and tracker runs unless marked.

**Missed, although both annotators had it**

- [direct, ES2007d] gold: Project Manager | email cost sheet to team | intention | active | "Okay, let's just save this so I can e-mail it to you."
- [direct, ES2006b] gold: Project Manager | put minutes in shared folder | firm_commitment | active | deadline: as soon as I've written them | "Um I'll put the minutes in that project documents folder, / So I'll put it I'll put them there as soon as I've written them."
- [direct, ES2006a] gold: User Interface | come up with interface concept | intention | revised | "I need to um come up with uh interface concept"

**Missed, and only one annotator had it**

- [direct, ES2006c] gold: Team | include programmable feedback speaker | suggestion | revised | "our own manufacturing division ha has uh designed a new um uh programmable speech uh mm sorry uh speaker unit / So I mean this is also one of the n dev new developments which we might consider if w..."
- [direct, ES2007a] gold: Team | design remote for TV and connected devices | intention | revised | "but the the functions that we're sure that we want are that it can control the T_V_, but also devices connected to the to the T_V_, I mean, be able to operate / D_V_D_ players, things like that."
- [direct, ES2007a] gold: Team | look into whether the ideas are feasible | suggestion | proposed | "what we're doing at the moment is just saying what what we'd like, and then after we after we've found out what we can like, some different ideas, we can then go and do the research to find out if ..."

**Extra prediction, no counterpart**

- [tracker, AlamedaCC_12202016_2016-3633] system: unknown | collect the complete picture of the financial situation, including the audited financials | intention | active | deadline: right now | "What we are trying to do right now is collect the information, the complete picture of the financial situation, and that includes the audited financials."
- [tracker, AlamedaCC_12202016_2016-3633] system: staff | return an analysis declaring Sanctuary City a policy refusing to honor mandates regarding massive restaurant tournaments policy, refusing to register individuals based on their religious beliefs, and a resolution reaffirming the city's commitment to lesbian, gay, bisexual and transgender rights. Religious freedoms and social and economic justice | suggestion | proposed | "Considered directing staff to return to council with an analysis declaring Sanctuary City a policy refusing to honor mandates regarding massive restaurant tournaments policy, refusing to register i..."
- [direct, AlamedaCC_12202016_2016-3633] system: city staff | return to council an analysis declaring Sanctuary City a policy refusing to honor mandates regarding massive restaurant tournaments policy, refusing to register individuals based on their religious beliefs | suggestion | proposed | "directing staff to return to council with an analysis declaring Sanctuary City a policy refusing to honor mandates regarding massive restaurant tournaments policy, refusing to register individuals ..."

**Extra prediction, contested (an annotator had it, adjudication dropped it)**

- [direct, ES2006b] system: Marketing Expert | watch trends | firm_commitment | revised | "you're watching trends to see how we go"<br>first pass: Marketing | watch trends | suggestion | revised | "and you're watching trends to see how we go"
- [direct, AlamedaCC_07072015_2015-1793] system: unknown | bring back this matter with the modification so it can be considered | intention | active | deadline: September | "I would suggest that it come back, but not until September. / Yes. / All right. But with the modification. So that it's something that we can consider."<br>first pass: Councilmember Desai | bring back hotel tax referral | firm_commitment | active | deadline: September | "it's phrased as to draft a policy and that isn't actually what the council member is seeking in his referral. / I would suggest that it come back, but not until September. / All right. But with the..."
- [tracker, ES2006b] system: Marketing | conduct trend watching in the conceptual design | firm_commitment | revised | "and you're watching trends"<br>first pass: Marketing | watch trends | suggestion | revised | "and you're watching trends to see how we go"

**Extra prediction, near miss**

- [direct, KingCountyCC_07202022_2022-0197] system: OPM Director Brendan McCluskey | look at every potential option | intention | active | "I don't know, Brendan, if you want to add to that / I think that, you know, we want to take a very comprehensive and complete approach to this so that we want to look at every potential option that..."<br>closest gold: executive | develop operational extreme weather sheltering plan | suggestion | revised | "requesting that the executive develop an operational plan for sheltering the most vulnerable King County residents in the event of extreme cold heat or wildlife smoke"
- [tracker, ES2007c] system: Team | decide the buttons | intention | completed | "then if we use double curved case, then we have to u choose rubber push-buttons, / Yep, but we're going for the simple buttons. / So rubber rubber keys, yeah."<br>closest gold: Team | decide user interface concept | intention | completed | "And so basically I consulted with our manufacturing division. / Uh I also took uh Reissa's marketing findings from the last meeting into consideration / Okay. Well let's um so w what are our defini..."
- [direct, SeattleCityCouncil_09242018_Res 31841] system: Department of Transportation | work with the community in the transportation plan process | suggestion | proposed | deadline: in the next two years | "to work with the community in that process in the next two years. / I want to make sure there's opportunity for neighbors and advocates to be providing continuous input on what is going to be in th..."<br>closest gold: Department of Construction Inspections, Seattle Center, Seattle Department of Transportation | report on arena transportation projects | firm_commitment | active | "Resolution 318 41 requesting reports from the Seattle Department of Transportation and the Department of Construction Inspections and the Seattle Center identifying transportation projects in the v..."

**Force error: intention vs. firm commitment**

- [direct, ES2006d] system: Team | use a simple beeper for the locator | intention | active | "We're gonna have a beep. / But yeah, it's it's not like sample speaker, but it will just beep, so we still have the locate."<br>gold: Team | use a simple beeper for the locator | firm_commitment | active | "Well the speaker uh the sample speaker is is expensive, but we could just have some some very very easy device that just beeps. / We're gonna have a beep. / But yeah, it's it's not like sample spea..."
- [direct, ES2006a] system: Interface Designer Maarika | develop interface concept | firm_commitment | revised | "in the conceptual design stage I need to um come up with uh interface concept"<br>gold: User Interface | come up with interface concept | intention | revised | "I need to um come up with uh interface concept"
- [direct, ES2007c] system: Project Manager | talk to the bosses | intention | active | "And I will be uh talking to the bosses, basically"<br>gold: Project Manager | talk to the bosses | firm_commitment | active | "And I will be uh / talking to the bosses, basically, and uh"

**Owner error**

- [tracker, ES2006a] system: Gaurav | identify functions the product has to perform | intention | active | deadline: during the functional role | "my name is Gaurav / I'm supposed to design all the details of of the product um ho how it works and whatever it'll mm take during the functional role, what are the various functions that have to be..."<br>gold: Industrial Designer | design product details | intention | revised | "I'm supposed to design all the details of of the product um ho how it works and whatever it'll mm take during the functional role / you're looking at the working design, / Alright."
- [tracker, ES2006a] system: Maarika | design the technical functions of the remote control | firm_commitment | revised | deadline: at first | "at first I will be responsible for um for yeah, designing the technical functions of the um um of the remote control"<br>gold: User Interface | design technical functions of the remote | intention | revised | "I will be responsible for um for yeah, designing the technical functions of the um um of the remote control / you're looking at the technical functions design,"
- [direct, ES2007c] system: Team | include a lock button instead of a cover | firm_commitment | revised | "if we wanna have a lock of some sort it would have to be a button. / Yeah, the button that just does that, yeah."<br>gold: User Interface | look into lock button instead of a cover | firm_commitment | revised | "I I guess the fact uh also that we are having a rubber case uh would prevent us from having the cover function that we thought of before. / I mean, 'cause uh s so if we wanna have a lock of some so..."

**Status error**

- [tracker, ES2007c] system: Gabriel | come up with the user interface design | firm_commitment | active | deadline: by the next meeting | "get together by the next meeting / Um Gabriel, you're gonna be working on, you know come up with the the user interface design. / Okay."<br>gold: User Interface | work on user interface design | firm_commitment | revised | deadline: by the next meeting | "Um Gabriel, you're gonna be working on, you know come up with the the user interface design. / Mm, I think we all know what we need to do now."
- [tracker, ES2007b] system: Team | investigate the medical background of repetitive strain injury when designing the ergonomics | intention | active | deadline: when designing the ergonomics of | "that's something we should have a look into then i when desi when designing the ergonomics of / see have a look if um there's any w any medical background we can find out about this."<br>gold: Team | look into RSI medical info | suggestion | proposed | "so that's something we should have a look into then i when desi when designing the ergonomics of / see have a look if um there's any w any medical background we can find out about this."
- [tracker, ES2006c] system: Project Manager | include the speaker | conditional_promise | completed | "Yeah, but it it I think it should be quite cheap because it's from our own company, yeah. / Yeah, okay, so so th this is in as well then, the sample speaker. Yeah."<br>gold: Team | include programmable feedback speaker | firm_commitment | revised | "Yeah, okay, so so th this is in as well then, the sample speaker."

**Revision not linked (both versions found, no link)**

- [direct, ES2006b] gold old: Industrial Designer, Marketing, User Interface | email presentations | firm_commitment | revised | deadline: once you go back | "would you three mind emailing me your presentations? Once we you don't have to do it now but when once you go back, / Okay, yeah, afterwards, yeah, okay. / Right sure. / Send me your presentations ..."<br>gold new: Industrial Designer, Marketing, User Interface | put presentations in shared folder | firm_commitment | active | deadline: once you go back | "Oh, so y you want our um PowerPoint presentations in there, hey? / Yeah, that would be great. / Oh so so we'll just put them i there, / Oh yeah, put them in there. / then you don't have to email them."
- [tracker, ES2006b] gold old: User Interface | come up with interface concept | intention | revised | "I need to um come up with uh interface concept"<br>gold new: User Interface | come up with interface concept | firm_commitment | revised | "You'll be looking you'll be looking at the user interface concept, / Uh something conceptual, yeah."
- [direct, ES2006b] gold old: Project Manager | take and send meeting minutes | firm_commitment | revised | deadline: after the meeting | "Um I'll act as secretary for this meeting and just take minutes as we go through, and then I'll send them to you after the meeting."<br>gold new: Project Manager | put minutes in shared folder | firm_commitment | active | deadline: as soon as I've written them | "Um I'll put the minutes in that project documents folder, / So I'll put it I'll put them there as soon as I've written them."

