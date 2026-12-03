# Gold annotations

```
gold.json                 gold the pipeline scores against (config: gold_path)
legacy_pre_guide.json     first gold, before the Annotation Guide (history only)
annotations/
  annotator_a/
    meetingbank/<meeting_id>.json    one file per MeetingBank meeting
    ami/<series>.json                one file per AMI series (ES2006.json, ...)
  annotator_b/
    (same layout)
adjudicated/              final agreed labels after both passes (same layout)
```

## Rules for annotators

- **Source text.** Quote evidence from `data/meetingbank/transcripts_txt/` or
  `data/ami/transcripts_txt/` only. Copy the words, never the `Speaker N:` label or role prefix.
- **File format.** A JSON list of records in the Annotation Guide format. Every record has a
  `uid` (the meeting ID).
- **MeetingBank: one file per meeting**, named exactly like the transcript:
  `DenverCityCouncil_03292022_22-0278.json`.
- **AMI: one file per series** (`ES2006.json`) holding the records for all four meetings
  (a–d). Each record's `uid` is the meeting where it was said (`ES2006b`).
  `commitment_id`s are unique within the series, so a revision in `ES2006c` can set
  `revision_of` to a commitment from `ES2006a`.
- **No commitments?** Save the file anyway with `[]`, so it's clear the meeting was done.
- **Work blind.** Don't open the other annotator's folder, `gold.json`, or `adjudicated/`
  until both of you have finished that meeting.

## Labeling rules (agreed by the team)

- **owner**
  - A named person: the name as said in the transcript, with the title if one is used
    (`Councilman Clark`). If the person is mentioned several ways, use the fullest form.
  - Never `Speaker N`. Those labels are automatic and often wrong.
  - No name: the role if it's clear (`city staff`, `city manager`). In AMI the speaker labels are
    roles, so use them directly (`Project Manager`).
  - `Team`: the people in the conversation take the task on together, with no single person
    responsible ("we'll get that done", "let's all look at it"). This applies in both
    MeetingBank and AMI.
  - A named body or department ("the committee", "Public Works", "council staff") is a role, not
    `Team`. Write it as said.
  - Otherwise `unknown`.
- **Skip meeting procedure:** roll call, voting, "ordered published", putting items on the
  screen.
- **deadline:** only when a time is actually said that you could check afterwards (`next week`,
  `for final`, `July 15th`, `immediately`). Vague timing with no limit, such as "at some point",
  "shortly" or "soon" → `null`.
- **uncertainty**
  - `owner` is `unknown` → always `true`.
  - Otherwise `true` only if something important is unclear, such as who is being spoken to or
    which task is meant. Else `false`.
