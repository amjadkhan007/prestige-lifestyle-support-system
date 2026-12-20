
import json

import pytest

import prestige_support.ai_result_processor as processor
from prestige_support.ai_result_processor import (
    process_ai_results,
    validate_ai_result,
)


WORKFLOW_ID = "test_workflow"


def create_sample_result(complaint_id="CUST001"):
    """Create a valid sample AI response."""

    return {
        "complaint_id": complaint_id,
        "category": "Product Defect",
        "priority": "High",
        "complaint_summary": "The watch stopped working.",
        "customer_intent": "The customer wants a replacement.",
        "classification_rationale": "The product stopped functioning.",
        "recommended_resolution": "Investigate the defect.",
        "suggested_customer_response": "We apologize for the inconvenience.",
        "escalation_required": False,
        "escalation_reason": None,
        "confidence": 90,
    }


def write_response(directory, filename, result):
    """Write a sample JSON response inside the workflow directory."""

    workflow_dir = directory / WORKFLOW_ID
    workflow_dir.mkdir(parents=True, exist_ok=True)

    file_path = workflow_dir / filename

    file_path.write_text(
        json.dumps(result),
        encoding="utf-8"
    )

    return file_path


def test_validate_ai_result_valid():
    """Test validation of a correctly structured AI response."""

    result = create_sample_result()

    errors = validate_ai_result(result)

    assert errors == []


def test_validate_ai_result_missing_field():
    """Test that missing required fields are detected."""

    result = create_sample_result()
    del result["category"]

    errors = validate_ai_result(result)

    assert any("Missing required fields" in error for error in errors)


def test_validate_ai_result_invalid_values():
    """Test that invalid categories, priorities and confidence are rejected."""

    result = create_sample_result()
    result["category"] = "Electronics"
    result["priority"] = "Urgent"
    result["confidence"] = True

    errors = validate_ai_result(result)

    assert any("Invalid category" in error for error in errors)
    assert any("Invalid priority" in error for error in errors)
    assert any("confidence" in error for error in errors)


def test_process_ai_results_valid_response(tmp_path, monkeypatch):
    """Test processing a valid AI response file."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    write_response(
        tmp_path,
        "CUST001.json",
        create_sample_result()
    )

    result = process_ai_results(["CUST001"], WORKFLOW_ID)

    assert result.total_files == 1
    assert len(result.valid_results) == 1
    assert result.invalid_files == []
    assert result.missing_complaint_ids == []


def test_process_ai_results_malformed_json(tmp_path, monkeypatch):
    """Test handling of malformed JSON files."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    workflow_dir = tmp_path / WORKFLOW_ID
    workflow_dir.mkdir()

    (workflow_dir / "CUST001.json").write_text(
        '{"complaint_id": "CUST001"',
        encoding="utf-8"
    )

    result = process_ai_results(["CUST001"], WORKFLOW_ID)

    assert len(result.valid_results) == 0
    assert len(result.invalid_files) == 1
    assert result.missing_complaint_ids == ["CUST001"]


def test_process_ai_results_unknown_complaint_id(tmp_path, monkeypatch):
    """Test detection of responses for unknown complaints."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    write_response(
        tmp_path,
        "CUST999.json",
        create_sample_result("CUST999")
    )

    result = process_ai_results(["CUST001"], WORKFLOW_ID)

    assert result.unknown_complaint_ids == ["CUST999"]
    assert result.missing_complaint_ids == ["CUST001"]
    assert len(result.valid_results) == 0


def test_process_ai_results_duplicate_responses(tmp_path, monkeypatch):
    """Test detection of duplicate valid responses."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    write_response(
        tmp_path,
        "response1.json",
        create_sample_result("CUST001")
    )

    write_response(
        tmp_path,
        "response2.json",
        create_sample_result("CUST001")
    )

    result = process_ai_results(["CUST001"], WORKFLOW_ID)

    assert result.duplicate_complaint_ids == ["CUST001"]
    assert len(result.valid_results) == 0
    assert len(result.invalid_files) == 2
    assert result.missing_complaint_ids == ["CUST001"]


def test_process_ai_results_missing_responses(tmp_path, monkeypatch):
    """Test identification of complaints without AI responses."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    result = process_ai_results(
        ["CUST001", "CUST002"],
        WORKFLOW_ID
    )

    assert result.total_files == 0
    assert result.missing_complaint_ids == ["CUST001", "CUST002"]
    assert result.valid_results == []


def test_process_ai_results_uses_workflow_directory(
    tmp_path, monkeypatch
):
    """Test that responses are read from the requested workflow."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    write_response(
        tmp_path,
        "CUST001.json",
        create_sample_result()
    )

    result = process_ai_results(
        ["CUST001"],
        WORKFLOW_ID
    )

    assert result.total_files == 1
    assert len(result.valid_results) == 1
    assert result.missing_complaint_ids == []


def test_different_workflows_have_separate_responses(
    tmp_path, monkeypatch
):
    """Test that responses from another workflow are not processed."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    first_dir = tmp_path / "workflow_001"
    second_dir = tmp_path / "workflow_002"

    first_dir.mkdir()
    second_dir.mkdir()

    (second_dir / "CUST001.json").write_text(
        json.dumps(create_sample_result()),
        encoding="utf-8"
    )

    result = process_ai_results(
        ["CUST001"],
        "workflow_001"
    )

    assert result.total_files == 0
    assert result.valid_results == []
    assert result.missing_complaint_ids == ["CUST001"]


def test_process_ai_results_rejects_invalid_workflow_id(
    tmp_path, monkeypatch
):
    """Test that invalid workflow IDs are rejected."""

    monkeypatch.setattr(processor, "RESPONSES_DIR", tmp_path)

    with pytest.raises(ValueError):
        process_ai_results(
            ["CUST001"],
            "../invalid"
        )
