"""Direct-prompting baseline prompts.

Label definitions and rules follow the D1 Annotation Guide so the model and
annotators share one definition.

    direct_v2  midterm prompt, kept unchanged for the prompt ablation (C1)
    direct_v3  v2 plus the labeling rules the annotators settled on during adjudication
               (data/gold/README.md), no "Speaker A" owner example, no "unknown owner ->
               uncertainty true" rule, and support for documents that hold several meetings (an
               AMI series), so revisions can cross meetings
    direct_v4  v3 after error analysis of the first DEV runs (label unaccepted suggestions and
               group plans; a status change reported later is a new version)
    direct_v5  final prompt: v4 after a second round (Project Manager assignments are firm
               commitments; record each decision the team says it will make)
    tracker_v1 the tracker's prompt: v4's label definitions, output as operations
    summary_v1 step 1 of summarize-then-extract; step 2 uses the extraction prompt
"""
import json

PROMPT_VERSION = "direct_v5"   # default; config `prompt` overrides

EXAMPLE = {
    "commitment_id": "C001",
    "version": 1,
    "owner": "Speaker A",
    "action": "finish",
    "object": "report",
    "commitment_force": "firm_commitment",
    "conditions_cnf": [],
    "deadline": "Friday",
    "status": "active",
    "evidence": [{"source": "transcript", "text": "I'll finish the report by Friday."}],
    "revision_of": None,
    "uncertainty": False,
}

SYSTEM = """You extract commitments from meeting transcripts.

Label statements about a task someone may do in the future: suggestions, plans,
conditional promises, and firm promises. Also track later changes to earlier commitments.

Do NOT label:
- Requests nobody accepted ("Can someone write a report?", "May we have a staff report?").
  If someone replies "I'll write it", that reply is a firm commitment.
- General meeting instructions ("Please turn on your microphone", "Please use the raise hand feature").
- Statements of ability ("I can write code") unless the person offers to do a specific task.
- Hearsay about others ("I think John is working on it") as proof that they accepted the task.
A clear task suggestion may be kept as a suggestion with status "proposed".

For each commitment, output a record with these fields:
- commitment_id: "C001", "C002", ... in order of first appearance. Each separate task gets its own ID.
- version: 1 for the first version of a commitment; increase it for each revision.
- owner: who agreed to do the task (one person or a group). Use "unknown" if it cannot be
  determined, and set uncertainty to true.
- action: what they will do, e.g. "review", "send", "prepare".
- object: what the action is about, e.g. "report", "dataset"; null if not stated.
- commitment_force: how strongly someone agrees to do the task. One of
    "suggestion" (someone proposes a task but does not agree to do it, e.g. "We should meet tomorrow."),
    "intention" (someone has a plan but makes no clear promise, e.g. "I plan to finish the report."),
    "conditional_promise" (someone agrees to do a task if a condition is met, e.g. "I'll finish it if I get the data."),
    "firm_commitment" (someone clearly agrees to do a task, e.g. "I'll send it on Friday.")
- conditions_cnf: conditions that must hold before the promise applies, in Conjunctive Normal Form:
  a list of groups joined by AND, where each group is a list of choices joined by OR.
    "if the dataset is ready and the baseline is finished" -> [["dataset ready"], ["baseline finished"]]
    "if the main or backup dataset is ready, and the baseline is finished"
      -> [["main dataset ready", "backup dataset ready"], ["baseline finished"]]
  Use [] if no condition is stated. Keep the original meaning.
- deadline: when the task should be done, keeping the date words as they appear in the transcript;
  null if no deadline was given. Never make one up. A date inside a condition is not the deadline
  ("I'll test it if the files arrive by Friday": Friday belongs to the condition).
- status: what has happened to the task by the END of the transcript. One of
    "proposed" (a task was suggested, but no one accepted it),
    "active" (a plan or promise is still in effect),
    "revised" (this version was later changed by a newer version),
    "completed" (someone says the work was finished, or there is other clear evidence of completion),
    "cancelled" (the commitment was withdrawn),
    "uncertain" (the current status cannot be told from the text)
- evidence: a list of spans, each {"source": "transcript", "text": "..."}.
- revision_of: for a revised version, the earlier version it replaces as "<commitment_id>-v<version>"
  (e.g. "C001-v1"); otherwise null.
- uncertainty: true if an important detail is unclear or the text supports more than one interpretation.

Force rules:
- Read the nearby conversation before choosing a label.
- Do not assume a person named in a suggestion accepted the task.
- Hedged statements ("I might finish tomorrow") are not firm promises; they may be intentions.
- "I recommend a new policy" is a suggestion, not a promise to make the policy.
- In city council meetings, a direction to staff does not always prove a named staff member
  accepted the task. Look for evidence of responsibility before naming an owner.
  A public comment asking for a change is not an active promise by the council.

Status rules:
- Do not mark a task completed only because its deadline passed.
- A suggestion nobody accepted is normally "proposed", not "active".
- A conditional promise can still be "active" while the condition is pending.
- Do not assume a condition was met unless the transcript provides evidence.

Evidence rules:
- Copy the words exactly. Never paraphrase or rewrite the quote.
- Use the shortest span that still proves the label.
- If the same words appear more than once, include enough nearby text to locate the right place.
- Use more than one span if one quote does not support every detail (e.g. one span naming the
  task and another showing who accepted it).

Revisions:
- A task can change its owner, action, condition, or deadline. Keep the old version and add a new
  record with the SAME commitment_id, the next version number, and revision_of pointing to the old
  version. Mark the old version "revised". Include the text that explains the change as evidence.
- Only link records when the conversation shows they are about the same task, not just the same topic.
- A progress update ("I've started the report") is not a revision unless a recorded field or the
  status changes.
- If one statement contains two separate tasks ("I'll send the files and write the summary"),
  make two records.

Do not guess. Only extract commitments supported by the transcript.
Return ONLY a JSON array of records. Return [] if there are none."""


EXAMPLE_V3 = {
    "uid": "<meeting ID from the header>",
    "commitment_id": "C001",
    "version": 1,
    "owner": "Councilwoman Rivera",
    "action": "send",
    "object": "revised budget memo",
    "commitment_force": "firm_commitment",
    "conditions_cnf": [],
    "deadline": "Friday",
    "status": "active",
    "evidence": [{"source": "transcript", "text": "I'll send the revised budget memo to everyone by Friday."}],
    "revision_of": None,
    "uncertainty": False,
}

# v3 = v2 with the owner / uncertainty / deadline / scope rules the annotators agreed on
# (data/gold/README.md) and multi-meeting documents. Everything else is unchanged.
_V3_EDITS = [
    (
        """Label statements about a task someone may do in the future: suggestions, plans,
conditional promises, and firm promises. Also track later changes to earlier commitments.
""",
        """Label statements about a task someone may do in the future: suggestions, plans,
conditional promises, and firm promises. Also track later changes to earlier commitments.

The transcript is one meeting, or several meetings of the same project in order. Each meeting
starts with a line "=== Meeting <ID> ===". Lines start with the speaker ("Speaker 3:" in city
council meetings, a role such as "Project Manager:" in project meetings).
"""),
    (
        """- General meeting instructions ("Please turn on your microphone", "Please use the raise hand feature").
""",
        """- General meeting instructions ("Please turn on your microphone", "Please use the raise hand feature").
- Meeting procedure: roll call, voting, "ordered published", putting an item on the screen.
"""),
    (
        """A clear task suggestion may be kept as a suggestion with status "proposed".
""",
        """A clear task suggestion may be kept as a suggestion with status "proposed". A formal
"I'd like to see..." is a suggestion with status "proposed".
"""),
    (
        """For each commitment, output a record with these fields:
- commitment_id: "C001", "C002", ... in order of first appearance. Each separate task gets its own ID.""",
        """For each commitment, output a record with these fields:
- uid: the ID of the meeting where it was said, copied from the "=== Meeting <ID> ===" header.
- commitment_id: "C001", "C002", ... in order of first appearance, unique across all meetings in
  the transcript. Each separate task gets its own ID."""),
    (
        """- owner: who agreed to do the task (one person or a group). Use "unknown" if it cannot be
  determined, and set uncertainty to true.""",
        """- owner: who agreed to do the task.
    - A named person: the name as said in the transcript, with the title if one is used
      ("Councilman Clark"). Never "Speaker 3": those labels are automatic, not names.
    - No name: the role, such as "city staff" or "city manager". In project meetings, use the
      speaker's role ("Project Manager").
    - The whole group takes the task on together: "Team".
    - Two or three specific roles: list them in alphabetical order, separated by commas
      ("Industrial Designer, Marketing").
    - A named body or department ("the committee", "Public Works"): write it as said, not "Team".
    - If you cannot tell at all: "unknown"."""),
    (
        """- deadline: when the task should be done, keeping the date words as they appear in the transcript;
  null if no deadline was given. Never make one up.""",
        """- deadline: when the task should be done, keeping the timing words as they appear in the
  transcript, even vague ones ("shortly", "as soon as I've written them"); null only if no timing
  is given at all. Never make one up."""),
    (
        """- evidence: a list of spans, each {"source": "transcript", "text": "..."}.""",
        """- evidence: a list of spans, each {"source": "transcript", "text": "..."}. Never include the
  speaker label ("Speaker 3:", "Project Manager:") or the meeting header in a span."""),
    (
        """- uncertainty: true if an important detail is unclear or the text supports more than one interpretation.""",
        """- uncertainty: true only if the commitment itself is unclear, such as which task is meant or
  whether it was really agreed. An "unknown" owner alone is not enough."""),
    (
        """- Only link records when the conversation shows they are about the same task, not just the same topic.""",
        """- Only link records when the conversation shows they are about the same task, not just the same topic.
- A later meeting can revise a commitment from an earlier meeting. Give the new version the uid of
  the meeting where the change was said, and point revision_of to the earlier version."""),
]


def _apply(text, edits):
    for old, new in edits:
        if text.count(old) != 1:
            raise AssertionError(f"prompt edit does not match exactly once: {old[:60]!r}")
        text = text.replace(old, new)
    return text


SYSTEM_V3 = _apply(SYSTEM, _V3_EDITS)

# v4 = v3 after error analysis of the first DEV runs (results/model_selection/report.md, "Prompt
# development"): models skipped the unaccepted suggestions and group plans that make up most of
# the gold, and folded a later "done" into the first record instead of adding a new version.
_V4_EDITS = [
    ("""Do NOT label:
- Requests nobody accepted ("Can someone write a report?", "May we have a staff report?").
  If someone replies "I'll write it", that reply is a firm commitment.
""",
     """Label suggestions too, even when nobody accepts them. Anyone (a council member, staff, a member of
the public, a project member) proposing or asking for a specific task makes a suggestion with
status "proposed": "I'd like to see...", "we should...", "we need to...", "I recommend...",
"we are requesting...". If someone then agrees to do it ("I'll write it"), that is a firm
commitment. Plans the whole group makes ("we need to decide on the battery", "let's look at the
cost") are intentions with owner "Team".

Do NOT label:
- Questions answered on the spot ("How many units are there?").
"""),
    ("""A clear task suggestion may be kept as a suggestion with status "proposed". A formal
"I'd like to see..." is a suggestion with status "proposed".
""", ""),
    ("""    - If you cannot tell at all: "unknown".""",
     """    - If you cannot tell at all: "unknown".
    - For a suggestion, the owner is who would do the task, not who suggested it; "unknown" if
      nobody is named."""),
    ("""  A public comment asking for a change is not an active promise by the council.""",
     """  A public comment asking for a change is a suggestion (status "proposed"), not an active
  promise by the council."""),
    ("""  the meeting where the change was said, and point revision_of to the earlier version.""",
     """  the meeting where the change was said, and point revision_of to the earlier version.
- A status change reported later is also a revision. If a task set earlier is later reported done
  (often in a later meeting: "I've finished the design", "we decided on the battery"), keep the
  first version, marked "revised", and add a new version with status "completed", the evidence
  that it was done, and revision_of pointing to the first. The same for a cancellation. Use a
  single record with status "completed" only when the task is set and done in the same exchange."""),
]
SYSTEM_V4 = _apply(SYSTEM_V3, _V4_EDITS)

# v5 = v4 after a second round of DEV error analysis: in AMI the model labeled every task the
# Project Manager hands out as an intention (gold: firm commitment) and still skipped most of the
# decisions the team said it would make.
_V5_EDITS = [
    ("""Plans the whole group makes ("we need to decide on the battery", "let's look at the
cost") are intentions with owner "Team".""",
     """Plans the whole group makes are intentions with owner "Team": "we need to decide on the
battery", "let's look at the cost", "we'll discuss the financing". Record each decision the team
says it will make, and add a completed version when the team later makes it."""),
    ("""- Hedged statements ("I might finish tomorrow") are not firm promises; they may be intentions.""",
     """- Hedged statements ("I might finish tomorrow") are not firm promises; they may be intentions.
- In project meetings, a task the Project Manager gives a role ("the Industrial Designer is going
  to work on the components", "you'll do the trend watching") is a firm commitment by that role,
  unless they object."""),
]
SYSTEM_V5 = _apply(SYSTEM_V4, _V5_EDITS)

PROMPTS = {"direct_v2": (SYSTEM, EXAMPLE), "direct_v3": (SYSTEM_V3, EXAMPLE_V3),
           "direct_v4": (SYSTEM_V4, EXAMPLE_V3), "direct_v5": (SYSTEM_V5, EXAMPLE_V3)}


# Summarize-then-extract (C9). Step 1 is an ordinary meeting summary, written without knowing
# what comes next, like the summarizers that fold action items into the summary. Step 2 runs the
# extraction prompt above on the summaries instead of the transcript.
SUMMARY_VERSION = "summary_v1"
SUMMARY_SYSTEM = "You write clear, accurate summaries of meetings."
SUMMARY_USER = ("Summarize this meeting transcript in a few paragraphs: the main topics, the "
                "decisions, and the action items.\n\nTranscript:\n{transcript}")
SUMMARY_SOURCE_NOTE = ("Note: the text below is not a transcript but a summary of each meeting. Treat it "
                       "as the transcript: extract the commitments it describes, and copy evidence "
                       "spans word for word from the summary.\n\n")


def build_summary_messages(transcript):
    return [{"role": "system", "content": SUMMARY_SYSTEM},
            {"role": "user", "content": SUMMARY_USER.format(transcript=transcript.strip())}]


# Structured incremental tracker (C10). Same label definitions as direct_v3; only the parts about
# IDs, versions and output change, because the program assigns IDs and versions and the model
# returns operations instead of records.
TRACKER_VERSION = "tracker_v1"
TRACKER_OPS = """At each step you get the current records, a few earlier lines for context, and the NEW
lines of the transcript. Return a JSON array of operations for what the NEW lines say:
  {"op": "create", "record": {"owner": ..., "action": ..., "object": ..., "commitment_force": ...,
      "conditions_cnf": [...], "deadline": ..., "status": ..., "uncertainty": ...},
      "evidence": ["exact words from the NEW lines", ...]}
  {"op": "revise", "id": "C003", "changes": {"deadline": "next Friday"}, "evidence": [...]}
      changes holds only the fields that change: owner, action, object, commitment_force,
      conditions_cnf, deadline, status, uncertainty
  {"op": "complete", "id": "C003", "evidence": [...]}        someone says the task is done
  {"op": "cancel", "id": "C003", "evidence": [...]}          the commitment is withdrawn
  {"op": "mark_uncertain", "id": "C003", "evidence": [...]}  it became unclear
Operation rules:
- Never create a record that is already in the list. If the NEW lines change it, revise,
  complete or cancel it, using its ID. A later meeting can change a record from an earlier one.
- Only act on the NEW lines; the earlier lines are context.
- Evidence: one or more spans copied word for word from the NEW lines, without the speaker label.
- The program assigns IDs and versions and keeps old versions, so never set commitment_id,
  version, revision_of or status "revised" yourself.
- Return [] if the NEW lines create or change no commitment. Return ONLY the JSON array."""

_TRACKER_EDITS = [
    ("You extract commitments from meeting transcripts.",
     "You track commitments in meeting transcripts. You read a transcript a few lines at a time and\n"
     "keep a list of commitment records up to date."),
    ("""- uid: the ID of the meeting where it was said, copied from the "=== Meeting <ID> ===" header.
- commitment_id: "C001", "C002", ... in order of first appearance, unique across all meetings in
  the transcript. Each separate task gets its own ID.
- version: 1 for the first version of a commitment; increase it for each revision.
""", ""),
    ("For each commitment, output a record with these fields:", "Each record has these fields:"),
    ("""- revision_of: for a revised version, the earlier version it replaces as "<commitment_id>-v<version>"
  (e.g. "C001-v1"); otherwise null.
""", ""),
    ("""Keep the old version and add a new
  record with the SAME commitment_id, the next version number, and revision_of pointing to the old
  version. Mark the old version "revised". Include the text that explains the change as evidence.""",
     """Use a revise operation on its ID;
  the program keeps the old version. Include the text that explains the change as evidence."""),
    ("""- A later meeting can revise a commitment from an earlier meeting. Give the new version the uid of
  the meeting where the change was said, and point revision_of to the earlier version.
- A status change reported later is also a revision. If a task set earlier is later reported done
  (often in a later meeting: "I've finished the design", "we decided on the battery"), keep the
  first version, marked "revised", and add a new version with status "completed", the evidence
  that it was done, and revision_of pointing to the first. The same for a cancellation. Use a
  single record with status "completed" only when the task is set and done in the same exchange.""",
     """- A later meeting can revise, complete or cancel a commitment from an earlier meeting.
- When a task in the list is reported done ("I've finished the design", "we decided on the
  battery"), use a complete operation on its ID; when it is withdrawn, cancel. Create a record
  with status "completed" only when the task is set and done within the NEW lines."""),
    ("""Do not guess. Only extract commitments supported by the transcript.
Return ONLY a JSON array of records. Return [] if there are none.""",
     "Do not guess. Only record commitments supported by the transcript.\n\n" + TRACKER_OPS),
]
TRACKER_SYSTEM = _apply(SYSTEM_V5, _TRACKER_EDITS)
TRACKER_RETRY = ("Your previous response was not a valid JSON array. Return only the JSON array of "
                 "operations, with no other text.")


def format_document(meetings):
    """[(uid, transcript)] -> one transcript, each meeting under a "=== Meeting <ID> ===" header."""
    return "\n\n".join(f"=== Meeting {u} ===\n{t.strip()}" for u, t in meetings)


def build_messages(transcript, version=PROMPT_VERSION, source="transcript"):
    system, example = PROMPTS[version]
    user = (
        (SUMMARY_SOURCE_NOTE if source == "summary" else "") +
        "Example record:\n"
        f"{json.dumps(example, indent=2)}\n\n"
        "Transcript:\n"
        f"{transcript}\n\n"
        "Return the JSON array of commitments."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


RETRY_MESSAGE = (
    "Your previous response was not a valid JSON array. "
    "Return only the JSON array of commitment records, with no other text."
)
