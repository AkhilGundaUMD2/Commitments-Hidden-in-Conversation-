"""Shared setup for the tests. Run from the repo root: `python -m pytest` (all, ~1-2 min) or
`python -m pytest -m "not slow"` (unit tests only, a few seconds). No API key or network needed."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)   # the code reads config.yaml, data/ and results/ relative to the repo root

from src.schema import Commitment  # noqa: E402


def make(cid="C001", owner="Project Manager", action="send", obj="the minutes",
         force="firm_commitment", status="active", evidence="I'll send the minutes after the meeting",
         uid="M1", version=1, revision_of=None, **kw):
    """A Commitment with sensible defaults; override any field."""
    return Commitment.model_validate({
        "uid": uid, "commitment_id": cid, "version": version, "owner": owner, "action": action,
        "object": obj, "commitment_force": force, "status": status, "evidence": evidence,
        "revision_of": revision_of, **kw})


@pytest.fixture
def rec():
    return make
