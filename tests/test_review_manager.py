
import json

import pytest

import prestige_support.review_manager as manager
from prestige_support.review_manager import (
    create_review_record,
    generate_review_files,
)


def create_sample_result(complaint_id="CUST001"):
    """Create a sample validated AI result."""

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


def test_create_review_record():
    """Test creation of a human-review record."""

    ai_result = create_sample_result()

    record = create_review_record(ai_result, "workflow_001")

    assert record["workflow_id"] == "workflow_001"
    assert record["complaint_id"] == "CUST001"
    assert record["ai_result"] == ai_result
    assert record["review"]["status"] == "PENDING"
    assert record["review"]["reviewed_resolution"] == (
        ai_result["recommended_resolution"]
    )
    assert record["review"]["reviewed_customer_response"] == (
        ai_result["suggested_customer_response"]
    )


def test_generate_review_files(tmp_path, monkeypatch):
    """Test generation of review files for multiple AI results."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    results = [
        create_sample_result("CUST001"),
        create_sample_result("CUST002"),
    ]

    generated_files = generate_review_files(results, "workflow_001")

    assert len(generated_files) == 2
    assert all(path.exists() for path in generated_files)

    review_data = json.loads(generated_files[0].read_text(encoding="utf-8"))

    assert review_data["complaint_id"] == "CUST001"
    assert review_data["review"]["status"] == "PENDING"


def test_generate_review_files_invalid_workflow_id(tmp_path, monkeypatch):
    """Test rejection of an unsafe workflow ID."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    with pytest.raises(ValueError, match="Invalid workflow ID"):
        generate_review_files(
            [create_sample_result()],
            "../invalid"
        )


def test_generate_review_files_invalid_complaint_id(tmp_path, monkeypatch):
    """Test rejection of an unsafe complaint ID."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    with pytest.raises(ValueError, match="Invalid complaint ID"):
        generate_review_files(
            [create_sample_result("../invalid")],
            "workflow_001"
        )


def test_generate_review_files_prevents_overwrite(tmp_path, monkeypatch):
    """Test that existing review files are not overwritten."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    results = [create_sample_result()]

    generate_review_files(results, "workflow_001")

    with pytest.raises(FileExistsError, match="already exist"):
        generate_review_files(results, "workflow_001")


def test_generate_review_files_empty_results(tmp_path, monkeypatch):
    """Test handling of an empty AI result list."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    generated_files = generate_review_files([], "workflow_001")

    assert generated_files == []


def write_review(directory, filename, record):
    """Write a review record to a JSON file."""

    file_path = directory / filename
    file_path.write_text(
        json.dumps(record),
        encoding="utf-8"
    )
    return file_path


def create_sample_review(complaint_id="CUST001", status="APPROVED"):
    """Create a sample human-review record."""

    record = create_review_record(
        create_sample_result(complaint_id),
        "workflow_001"
    )
    record["review"]["status"] = status
    return record


def test_validate_review_record_valid():
    """Test validation of a valid review record."""

    record = create_sample_review()

    assert manager.validate_review_record(
        record, "workflow_001"
    ) == []


def test_process_review_files_approved(tmp_path, monkeypatch):
    """Test that approved recommendations are returned."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    write_review(
        workflow_dir,
        "CUST001.json",
        create_sample_review()
    )

    result = manager.process_review_files(
        "workflow_001", ["CUST001"]
    )

    assert len(result.approved_results) == 1
    assert result.approved_results[0]["complaint_id"] == "CUST001"
    assert result.invalid_files == []
    assert result.missing_complaint_ids == []


def test_process_review_files_modified(tmp_path, monkeypatch):
    """Test that modified recommendations replace AI recommendations."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    record = create_sample_review(status="MODIFIED")
    record["review"]["reviewed_resolution"] = "Replace the watch."
    record["review"]["reviewed_customer_response"] = (
        "We will arrange a replacement for you."
    )

    write_review(workflow_dir, "CUST001.json", record)

    result = manager.process_review_files(
        "workflow_001", ["CUST001"]
    )

    approved = result.approved_results[0]

    assert approved["recommended_resolution"] == "Replace the watch."
    assert approved["suggested_customer_response"] == (
        "We will arrange a replacement for you."
    )


def test_process_review_files_rejected_and_pending(tmp_path, monkeypatch):
    """Test that rejected and pending records are not approved."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    write_review(
        workflow_dir,
        "CUST001.json",
        create_sample_review("CUST001", "REJECTED")
    )

    write_review(
        workflow_dir,
        "CUST002.json",
        create_sample_review("CUST002", "PENDING")
    )

    result = manager.process_review_files(
        "workflow_001", ["CUST001", "CUST002"]
    )

    assert result.approved_results == []
    assert result.rejected_complaint_ids == ["CUST001"]
    assert result.pending_complaint_ids == ["CUST002"]


def test_process_review_files_invalid_status(tmp_path, monkeypatch):
    """Test that an invalid review status is rejected."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    record = create_sample_review()
    record["review"]["status"] = "UNKNOWN"

    write_review(workflow_dir, "CUST001.json", record)

    result = manager.process_review_files(
        "workflow_001", ["CUST001"]
    )

    assert result.approved_results == []
    assert len(result.invalid_files) == 1
    assert result.missing_complaint_ids == ["CUST001"]


def test_process_review_files_malformed_json(tmp_path, monkeypatch):
    """Test handling of malformed review JSON."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    (workflow_dir / "CUST001.json").write_text(
        '{"complaint_id":',
        encoding="utf-8"
    )

    result = manager.process_review_files(
        "workflow_001", ["CUST001"]
    )

    assert len(result.invalid_files) == 1
    assert result.missing_complaint_ids == ["CUST001"]


def test_process_review_files_duplicate_reviews(tmp_path, monkeypatch):
    """Test detection of duplicate reviews."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    write_review(
        workflow_dir,
        "response1.json",
        create_sample_review()
    )

    write_review(
        workflow_dir,
        "response2.json",
        create_sample_review()
    )

    result = manager.process_review_files(
        "workflow_001", ["CUST001"]
    )

    assert result.duplicate_complaint_ids == ["CUST001"]
    assert result.approved_results == []
    assert result.missing_complaint_ids == ["CUST001"]


def test_process_review_files_unknown_and_missing_ids(tmp_path, monkeypatch):
    """Test detection of unknown and missing complaint IDs."""

    monkeypatch.setattr(manager, "REVIEWS_DIR", tmp_path)

    workflow_dir = tmp_path / "workflow_001"
    workflow_dir.mkdir()

    write_review(
        workflow_dir,
        "CUST999.json",
        create_sample_review("CUST999")
    )

    result = manager.process_review_files(
        "workflow_001", ["CUST001"]
    )

    assert result.unknown_complaint_ids == ["CUST999"]
    assert result.missing_complaint_ids == ["CUST001"]
    assert result.approved_results == []
