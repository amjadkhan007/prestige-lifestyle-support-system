
import json
from dataclasses import dataclass
from pathlib import Path
import re

from prestige_support.config import PROJECT_ROOT


RESPONSES_DIR = PROJECT_ROOT / "ai_analysis" / "responses"

REQUIRED_FIELDS = {
    "complaint_id",
    "category",
    "priority",
    "complaint_summary",
    "customer_intent",
    "classification_rationale",
    "recommended_resolution",
    "suggested_customer_response",
    "escalation_required",
    "escalation_reason",
    "confidence",
}

VALID_CATEGORIES = {
    "Product Defect",
    "Delivery",
    "Return & Refund",
    "Billing & Payment",
    "Warranty",
    "Customer Service",
    "Product Information",
    "Order Management",
    "Other",
}

VALID_PRIORITIES = {
    "Critical",
    "High",
    "Medium",
    "Low",
}

TEXT_FIELDS = {
    "complaint_summary",
    "customer_intent",
    "classification_rationale",
    "recommended_resolution",
    "suggested_customer_response",
}


@dataclass
class AIResultProcessingResult:
    """Store AI result processing and validation results."""

    total_files: int
    valid_results: list[dict]
    invalid_files: list[dict]
    missing_complaint_ids: list[str]
    duplicate_complaint_ids: list[str]
    unknown_complaint_ids: list[str]


def validate_workflow_id(workflow_id):
    """Validate the workflow ID before accessing its directory."""

    if (
        not isinstance(workflow_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workflow_id)
    ):
        raise ValueError("Invalid workflow ID.")


def validate_ai_result(result):
    """Validate the structure and values of one AI response."""

    errors = []

    if not isinstance(result, dict):
        return ["JSON response must be an object."]

    missing_fields = REQUIRED_FIELDS - set(result.keys())
    unexpected_fields = set(result.keys()) - REQUIRED_FIELDS

    if missing_fields:
        errors.append(
            f"Missing required fields: {sorted(missing_fields)}"
        )

    if unexpected_fields:
        errors.append(
            f"Unexpected fields: {sorted(unexpected_fields)}"
        )

    complaint_id = result.get("complaint_id")

    if not isinstance(complaint_id, str) or not complaint_id.strip():
        errors.append("complaint_id must be a non-empty string.")

    category = result.get("category")

    if not isinstance(category, str) or category not in VALID_CATEGORIES:
        errors.append(f"Invalid category: {category}")

    priority = result.get("priority")

    if not isinstance(priority, str) or priority not in VALID_PRIORITIES:
        errors.append(f"Invalid priority: {priority}")

    for field in TEXT_FIELDS:
        value = result.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a non-empty string.")

    escalation_required = result.get("escalation_required")
    escalation_reason = result.get("escalation_reason")

    if not isinstance(escalation_required, bool):
        errors.append("escalation_required must be a Boolean.")

    if escalation_reason is not None and not isinstance(
        escalation_reason, str
    ):
        errors.append("escalation_reason must be a string or null.")

    if isinstance(escalation_required, bool):
        if escalation_required and (
            not isinstance(escalation_reason, str)
            or not escalation_reason.strip()
        ):
            errors.append(
                "escalation_reason must be provided when escalation is required."
            )

        if not escalation_required and escalation_reason is not None:
            errors.append(
                "escalation_reason must be null when escalation is not required."
            )

    confidence = result.get("confidence")

    if (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not 0 <= confidence <= 100
    ):
        errors.append("confidence must be a number between 0 and 100.")

    return errors


def process_ai_results(expected_complaint_ids, workflow_id):
    """Load and validate AI responses for a specific workflow."""

    validate_workflow_id(workflow_id)

    workflow_dir = RESPONSES_DIR / workflow_id
    workflow_dir.mkdir(parents=True, exist_ok=True)

    expected_ids = set(expected_complaint_ids)

    valid_candidates = {}
    invalid_files = []
    unknown_ids = []

    response_files = sorted(workflow_dir.glob("*.json"))

    for response_file in response_files:

        try:
            with open(
                response_file,
                mode="r",
                encoding="utf-8"
            ) as file:
                result = json.load(file)

        except (json.JSONDecodeError, OSError, UnicodeError) as error:
            invalid_files.append({
                "file_name": response_file.name,
                "errors": [f"Unable to read JSON response: {error}"],
            })
            continue

        errors = validate_ai_result(result)

        if isinstance(result, dict):
            complaint_id = result.get("complaint_id")

            if isinstance(complaint_id, str) and complaint_id.strip():

                if complaint_id not in expected_ids:
                    unknown_ids.append(complaint_id)
                    errors.append(
                        f"Unknown complaint ID: {complaint_id}"
                    )

                elif not errors:
                    valid_candidates.setdefault(
                        complaint_id, []
                    ).append({
                        "file_name": response_file.name,
                        "result": result,
                    })

        if errors:
            invalid_files.append({
                "file_name": response_file.name,
                "errors": errors,
            })

    # Identify duplicate responses and exclude all copies.
    duplicate_ids = [
        complaint_id
        for complaint_id, records in valid_candidates.items()
        if len(records) > 1
    ]

    valid_results = []

    for complaint_id, records in valid_candidates.items():

        if complaint_id in duplicate_ids:
            for record in records:
                invalid_files.append({
                    "file_name": record["file_name"],
                    "errors": [
                        f"Duplicate AI response for complaint ID: {complaint_id}"
                    ],
                })
        else:
            valid_results.append(records[0]["result"])

    valid_ids = {
        result["complaint_id"]
        for result in valid_results
    }

    missing_ids = sorted(expected_ids - valid_ids)

    return AIResultProcessingResult(
        total_files=len(response_files),
        valid_results=valid_results,
        invalid_files=invalid_files,
        missing_complaint_ids=missing_ids,
        duplicate_complaint_ids=sorted(duplicate_ids),
        unknown_complaint_ids=sorted(set(unknown_ids)),
    )
