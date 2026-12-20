
import csv

import pytest

import prestige_support.report_generator as generator
from prestige_support.report_generator import (
    generate_reports,
)


def create_sample_result(
    complaint_id="CUST001",
    category="Product Defect",
    priority="High",
    escalation_required=False,
):
    """Create a sample AI analysis result."""

    return {
        "complaint_id": complaint_id,
        "category": category,
        "priority": priority,
        "complaint_summary": "The watch stopped working.",
        "customer_intent": "The customer wants a replacement.",
        "classification_rationale": "The product stopped functioning.",
        "recommended_resolution": "Investigate the defect.",
        "suggested_customer_response": "We apologize for the inconvenience.",
        "escalation_required": escalation_required,
        "escalation_reason": (
            "Requires management attention."
            if escalation_required else None
        ),
        "confidence": 90,
    }


def test_generate_reports_creates_csv_and_txt(tmp_path, monkeypatch):
    """Test creation of all four report files."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    results = [create_sample_result()]

    paths = generate_reports(
        results,
        results,
        "workflow_001"
    )

    assert paths["draft"]["csv"].exists()
    assert paths["draft"]["txt"].exists()
    assert paths["final"]["csv"].exists()
    assert paths["final"]["txt"].exists()


def test_generate_csv_report_contains_all_fields(tmp_path, monkeypatch):
    """Test that CSV contains the expected columns and data."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    results = [create_sample_result()]

    paths = generate_reports(
        results,
        results,
        "workflow_001"
    )

    with open(
        paths["draft"]["csv"],
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    assert reader.fieldnames == generator.REPORT_FIELDS
    assert len(rows) == 1
    assert rows[0]["complaint_id"] == "CUST001"
    assert rows[0]["category"] == "Product Defect"


def test_final_report_contains_only_approved_results(
    tmp_path, monkeypatch
):
    """Test that final reports exclude unapproved AI results."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    draft_results = [
        create_sample_result("CUST001"),
        create_sample_result("CUST002"),
        create_sample_result("CUST003"),
    ]

    approved_results = [
        create_sample_result("CUST001"),
        create_sample_result("CUST003"),
    ]

    paths = generate_reports(
        draft_results,
        approved_results,
        "workflow_001"
    )

    with open(
        paths["final"]["csv"],
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert {row["complaint_id"] for row in rows} == {
        "CUST001", "CUST003"
    }


def test_text_report_contains_summary_and_breakdowns(
    tmp_path, monkeypatch
):
    """Test summary statistics in the TXT report."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    results = [
        create_sample_result(
            "CUST001",
            "Product Defect",
            "High",
            True
        ),
        create_sample_result(
            "CUST002",
            "Delivery",
            "Medium",
            False
        ),
    ]

    paths = generate_reports(
        results,
        results,
        "workflow_001"
    )

    content = paths["draft"]["txt"].read_text(encoding="utf-8")

    assert "Total complaints: 2" in content
    assert "Escalations required: 1" in content
    assert "Product Defect: 1" in content
    assert "Delivery: 1" in content
    assert "High: 1" in content
    assert "Medium: 1" in content
    assert "CUST001" in content
    assert "Requires management attention." in content


def test_final_text_report_uses_approved_results(
    tmp_path, monkeypatch
):
    """Test that final TXT report excludes unapproved complaints."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    draft_results = [
        create_sample_result("CUST001"),
        create_sample_result("CUST002"),
    ]

    approved_results = [
        create_sample_result("CUST001"),
    ]

    paths = generate_reports(
        draft_results,
        approved_results,
        "workflow_001"
    )

    content = paths["final"]["txt"].read_text(encoding="utf-8")

    assert "Total complaints: 1" in content
    assert "CUST001" in content
    assert "CUST002" not in content


def test_generate_reports_handles_empty_results(
    tmp_path, monkeypatch
):
    """Test report generation when no results are available."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    paths = generate_reports(
        [],
        [],
        "workflow_001"
    )

    assert paths["draft"]["csv"].exists()
    assert paths["final"]["csv"].exists()

    content = paths["draft"]["txt"].read_text(encoding="utf-8")

    assert "Total complaints: 0" in content
    assert "No complaint results available." in content


def test_generate_reports_rejects_invalid_workflow_id(
    tmp_path, monkeypatch
):
    """Test rejection of unsafe workflow IDs."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    with pytest.raises(ValueError, match="Invalid workflow ID"):
        generate_reports([], [], "../invalid")


def test_generate_reports_separates_workflows(
    tmp_path, monkeypatch
):
    """Test that separate workflows have separate report directories."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    results = [create_sample_result()]

    first = generate_reports(results, results, "workflow_001")
    second = generate_reports(results, results, "workflow_002")

    assert first["draft"]["csv"] != second["draft"]["csv"]
    assert first["draft"]["csv"].exists()
    assert second["draft"]["csv"].exists()


def test_text_report_handles_no_escalations(
    tmp_path, monkeypatch
):
    """Test TXT output when no complaints require escalation."""

    monkeypatch.setattr(generator, "REPORTS_DIR", tmp_path)

    results = [create_sample_result()]

    paths = generate_reports(
        results,
        results,
        "workflow_001"
    )

    content = paths["draft"]["txt"].read_text(encoding="utf-8")

    assert "No escalations required." in content
