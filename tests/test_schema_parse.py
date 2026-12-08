"""The record schema and the parser that turns raw model text into records."""
import pytest
from pydantic import ValidationError

from src.parse import ParseError, extract_json_array, parse_records
from src.schema import Commitment

GOOD = {"commitment_id": "C001", "owner": "Marketing", "action": "send", "object": "trend report",
        "commitment_force": "firm_commitment", "status": "active", "evidence": "I'll send the trend report"}


def test_labels_are_normalized_and_evidence_coerced():
    c = Commitment.model_validate({**GOOD, "commitment_force": "Firm commitment", "status": " Active"})
    assert c.commitment_force == "firm_commitment" and c.status == "active"
    assert [e.text for e in c.evidence] == ["I'll send the trend report"]


def test_condition_is_flattened_from_cnf():
    c = Commitment.model_validate({**GOOD, "conditions_cnf": [["budget approved", "manager agrees"], ["before May"]]})
    assert c.condition == "budget approved OR manager agrees AND before May"


@pytest.mark.parametrize("field,value", [("commitment_force", "promise"), ("status", "done")])
def test_unknown_labels_are_rejected(field, value):
    with pytest.raises(ValidationError):
        Commitment.model_validate({**GOOD, field: value})


def test_missing_action_is_rejected():
    with pytest.raises(ValidationError):
        Commitment.model_validate({k: v for k, v in GOOD.items() if k != "action"})


@pytest.mark.parametrize("text", [
    '[{"a": 1}]',
    '```json\n[{"a": 1}]\n```',                      # code fence
    'Here are the records:\n[{"a": 1}]\nDone.',      # text around the array
    '{"records": [{"a": 1}]}',                       # array wrapped in an object
])
def test_json_array_is_found(text):
    assert extract_json_array(text) == [{"a": 1}]


def test_empty_array_is_valid():
    assert extract_json_array("[]") == []


@pytest.mark.parametrize("text", ["No commitments in this meeting.", '[{"a": 1}', '{"a": 1}', ""])
def test_unparseable_output_raises(text):
    with pytest.raises(ParseError):
        extract_json_array(text)


def test_invalid_records_are_kept_apart_not_dropped_silently():
    text = '[%s, {"commitment_id": "C002", "commitment_force": "intention"}]' % __import__("json").dumps(GOOD)
    valid, invalid = parse_records(text, uid="ES2006a")
    assert len(valid) == 1 and valid[0].uid == "ES2006a"
    assert len(invalid) == 1 and "action" in invalid[0]["error"]
