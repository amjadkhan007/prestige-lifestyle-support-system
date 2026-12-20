
import json
import pytest
from datetime import datetime

from prestige_support import workflow


@pytest.fixture
def temporary_state_file(tmp_path, monkeypatch):
    """Use a temporary location instead of the real workflow state file."""

    monkeypatch.setattr(workflow, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        workflow,
        "WORKFLOW_STATE_FILE",
        tmp_path / "workflow_state.json"
    )

    return tmp_path


def test_create_workflow_state(temporary_state_file):

    state = workflow.create_workflow_state(
        ["CUST001", "CUST002"]
    )

    assert state["status"] == "NOT_STARTED"
    assert state["expected_complaint_ids"] == [
        "CUST001",
        "CUST002"
    ]
    assert state["workflow_id"]
    assert state["created_at"] == state["updated_at"]
    assert workflow.WORKFLOW_STATE_FILE.exists()


def test_load_workflow_state(temporary_state_file):

    original = workflow.create_workflow_state(["CUST001"])

    loaded = workflow.load_workflow_state()

    assert loaded == original


def test_load_missing_workflow_state(temporary_state_file):

    assert workflow.load_workflow_state() is None


def test_update_workflow_status(temporary_state_file):

    state = workflow.create_workflow_state(["CUST001"])

    workflow.update_workflow_status(
        state,
        "DATA_VALIDATED"
    )

    loaded = workflow.load_workflow_state()

    assert loaded is not None

    assert loaded["status"] == "DATA_VALIDATED"

    created_at = datetime.fromisoformat(loaded["created_at"])
    updated_at = datetime.fromisoformat(loaded["updated_at"])

    assert created_at.tzinfo is not None
    assert updated_at.tzinfo is not None


def test_update_invalid_status(temporary_state_file):

    state = workflow.create_workflow_state(["CUST001"])

    with pytest.raises(ValueError):
        workflow.update_workflow_status(
            state,
            "INVALID_STATUS"
        )


def test_load_invalid_json(temporary_state_file):

    workflow.WORKFLOW_STATE_FILE.write_text(
        "{invalid json",
        encoding="utf-8"
    )

    with pytest.raises(json.JSONDecodeError):
        workflow.load_workflow_state()


def test_load_invalid_workflow_status(temporary_state_file):

    workflow.WORKFLOW_STATE_FILE.write_text(
        json.dumps({
            "workflow_id": "test123",
            "status": "UNKNOWN",
            "expected_complaint_ids": []
        }),
        encoding="utf-8"
    )

    with pytest.raises(ValueError):
        workflow.load_workflow_state()
