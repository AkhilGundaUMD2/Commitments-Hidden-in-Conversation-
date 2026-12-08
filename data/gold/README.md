# Gold annotations

```
gold.json                 gold the pipeline scores against (config: gold_path); built from
                          adjudicated/ by `python -m src.build_gold`, never edited by hand
gold_midterm.json         gold used for the midterm runs, kept unchanged
legacy_pre_guide.json     first gold, before the Annotation Guide (history only)
annotations/
  annotator_a/
    meetingbank/<meeting_id>.json    one file per MeetingBank meeting
    ami/<series>.json                one file per AMI series (ES2006.json, ...)
  annotator_b/
    (same layout)
adjudicated/
  meetingbank/<meeting_id>.json      final labels we agreed on
  ami/<series>.json
```

## How to annotate

- Take the evidence from `data/meetingbank/transcripts_txt/` or `data/ami/transcripts_txt/`
  and copy the words as they are. Leave out `Speaker N:`, the role name and `{disfmarker}`.
- Each file is a JSON list of records in the Annotation Guide format, and every record needs a
  `uid` (the meeting ID).
- For MeetingBank, make one file per meeting and name it the same as the transcript, like
  `DenverCityCouncil_03292022_22-0278.json`.
- For AMI, make one file per series (`ES2006.json`) that has all four meetings in it. The `uid`
  is the meeting it came from (`ES2006b`). Keep `commitment_id`s unique across the whole
  series so a later meeting can revise something from an earlier one.
- If a meeting has nothing in it, save the file with `[]` anyway.
- Don't look at the other person's files, `gold.json` or `adjudicated/` until you're both done
  with that meeting.

## Labeling rules

These are the rules we agreed on. If something here doesn't match the Annotation Guide, go
with this.

1. Skip meeting procedure stuff like roll call, voting, "ordered published" or putting
   something on the screen.
2. A formal "I'd like to see..." counts as a `suggestion` with status `proposed`.
3. For the owner:
   - Use the person's name from the transcript, plus their title if they use one
     (`Councilman Clark`). Don't use `Speaker N`.
   - No name? Use the role, like `city staff` or `city manager`. In AMI just use the role
     (`Project Manager`).
   - If the task is for the whole group, put `Team`, even if nobody actually says "we".
      - Except in MeetingBank: there "we" can mean the council, the city, staff or the public,
       so a "we should..." or "we need to..." with no named doer gets `unknown`, not `Team`.
       In AMI "we" is always the project team, so `Team` stays.
   - If it's 2 or 3 specific roles, list them alphabetically, like
     `Industrial Designer, Marketing, User Interface`.
   - A department or group with a name ("the committee", "Public Works") goes in as said,
     not as `Team`.
   - If you can't tell at all, put `unknown`.
4. For the deadline, keep whatever timing they say, even vague stuff like `shortly` or
   `as soon as I've written them`. Only put `null` if there's no timing at all.
5. When a commitment changes, add a new version with the same `commitment_id`, bump the
   `version`, and set `revision_of` to the old one (`C001-v1`). Mark the old one as `revised`.
6. Only set uncertainty to `true` if the commitment itself is unclear, like which task they
   mean or whether it was really agreed. An `unknown` owner alone isn't enough.
