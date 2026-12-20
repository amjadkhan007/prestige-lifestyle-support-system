
import json
import re
from dataclasses import dataclass

from prestige_support.config import PROJECT_ROOT


REVIEWS_DIR = PROJECT_ROOT / "ai_analysis" / "reviews"


def create_review_record(ai_result, workflow_id):
    """Create a human-review record from one validated AI result."""

    return {
        "workflow_id": workflow_id,
        "complaint_id": ai_result["complaint_id"],
        "ai_result": ai_result,
        "review": {
            "status": "PENDING",
            "reviewed_resolution": ai_result["recommended_resolution"],
            "reviewed_customer_response": (
                ai_result["suggested_customer_response"]
            ),
            "reviewer_notes": "",
        },
    }


def generate_review_files(ai_results, workflow_id):
    """Generate one human-review JSON file per AI result."""

    if (
        not isinstance(workflow_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workflow_id)
    ):
        raise ValueError("Invalid workflow ID.")

    # Validate complaint IDs and prepare file paths
    review_files = []

    for ai_result in ai_results:
        complaint_id = ai_result.get("complaint_id")

        if (
            not isinstance(complaint_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]+", complaint_id)
        ):
            raise ValueError(
                f"Invalid complaint ID: {complaint_id}"
            )

        review_files.append(
            (complaint_id, create_review_record(ai_result, workflow_id))
        )

    workflow_dir = REVIEWS_DIR / workflow_id
    workflow_dir.mkdir(parents=True, exist_ok=True)

    # Avoid overwriting existing human decisions
    existing_files = [
        workflow_dir / f"{complaint_id}.json"
        for complaint_id, _ in review_files
        if (workflow_dir / f"{complaint_id}.json").exists()
    ]

    if existing_files:
        raise FileExistsError(
            "Review files already exist: "
            + ", ".join(path.name for path in existing_files)
        )

    generated_files = []

    for complaint_id, review_record in review_files:
        review_file = workflow_dir / f"{complaint_id}.json"

        with open(review_file, mode="x", encoding="utf-8") as file:
            json.dump(
                review_record,
                file,
                indent=4,
                ensure_ascii=False
            )
            file.write("\n")

        generated_files.append(review_file)

    return generated_files


VALID_REVIEW_STATUSES = {
    "PENDING",
    "APPROVED",
    "REJECTED",
    "MODIFIED",
}


@dataclass
class ReviewProcessingResult:
    """Store human-review processing and validation results."""

    total_files: int
    approved_results: list[dict]
    rejected_complaint_ids: list[str]
    pending_complaint_ids: list[str]
    invalid_files: list[dict]
    missing_complaint_ids: list[str]
    duplicate_complaint_ids: list[str]
    unknown_complaint_ids: list[str]


def validate_review_record(record, workflow_id):
    """Validate one human-review record."""

    errors = []

    if not isinstance(record, dict):
        return ["Review record must be a JSON object."]

    if record.get("workflow_id") != workflow_id:
        errors.append("Workflow ID does not match.")

    complaint_id = record.get("complaint_id")

    if (
        not isinstance(complaint_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", complaint_id)
    ):
        errors.append("Invalid complaint ID.")

    ai_result = record.get("ai_result")

    if not isinstance(ai_result, dict):
        errors.append("ai_result must be a JSON object.")
    else:
        if ai_result.get("complaint_id") != complaint_id:
            errors.append("AI result complaint ID does not match.")

        for field in (
            "recommended_resolution",
            "suggested_customer_response",
        ):
            if (
                not isinstance(ai_result.get(field), str)
                or not ai_result[field].strip()
            ):
                errors.append(
                    f"AI result field '{field}' must be a non-empty string."
                )

    review = record.get("review")

    if not isinstance(review, dict):
        errors.append("review must be a JSON object.")
        return errors

    status = review.get("status")

    if (
        not isinstance(status, str)
        or status not in VALID_REVIEW_STATUSES
    ):
        errors.append(f"Invalid review status: {status}")

    for field in (
        "reviewed_resolution",
        "reviewed_customer_response",
    ):
        value = review.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a non-empty string.")

    if not isinstance(review.get("reviewer_notes"), str):
        errors.append("reviewer_notes must be a string.")

    return errors


def process_review_files(workflow_id, expected_complaint_ids):
    """Load and process human-review decisions for one workflow."""

    if (
        not isinstance(workflow_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workflow_id)
    ):
        raise ValueError("Invalid workflow ID.")

    workflow_dir = REVIEWS_DIR / workflow_id
    expected_ids = set(expected_complaint_ids)

    response_files = (
        sorted(workflow_dir.glob("*.json"))
        if workflow_dir.exists()
        else []
    )

    invalid_files = []
    unknown_ids = []
    candidates = {}

    for review_file in response_files:
        try:
            with open(
                review_file,
                mode="r",
                encoding="utf-8"
            ) as file:
                record = json.load(file)

        except (json.JSONDecodeError, OSError, UnicodeError) as error:
            invalid_files.append({
                "file_name": review_file.name,
                "errors": [f"Unable to read review file: {error}"],
            })
            continue

        errors = validate_review_record(record, workflow_id)

        if isinstance(record, dict):
            complaint_id = record.get("complaint_id")

            if isinstance(complaint_id, str) and complaint_id.strip():
                if complaint_id not in expected_ids:
                    unknown_ids.append(complaint_id)
                    errors.append(
                        f"Unknown complaint ID: {complaint_id}"
                    )
                elif not errors:
                    candidates.setdefault(
                        complaint_id, []
                    ).append({
                        "file_name": review_file.name,
                        "record": record,
                    })

        if errors:
            invalid_files.append({
                "file_name": review_file.name,
                "errors": errors,
            })

    duplicate_ids = [
        complaint_id
        for complaint_id, records in candidates.items()
        if len(records) > 1
    ]

    approved_results = []
    rejected_ids = []
    pending_ids = []
    processed_ids = set()

    for complaint_id, records in candidates.items():

        if complaint_id in duplicate_ids:
            for item in records:
                invalid_files.append({
                    "file_name": item["file_name"],
                    "errors": [
                        f"Duplicate review for complaint ID: {complaint_id}"
                    ],
                })
            continue

        record = records[0]["record"]
        review = record["review"]
        status = review["status"]

        processed_ids.add(complaint_id)

        if status in {"APPROVED", "MODIFIED"}:
            approved_result = record["ai_result"].copy()

            approved_result["recommended_resolution"] = (
                review["reviewed_resolution"]
            )
            approved_result["suggested_customer_response"] = (
                review["reviewed_customer_response"]
            )

            approved_results.append(approved_result)

        elif status == "REJECTED":
            rejected_ids.append(complaint_id)

        elif status == "PENDING":
            pending_ids.append(complaint_id)

    missing_ids = sorted(expected_ids - processed_ids)

    return ReviewProcessingResult(
        total_files=len(response_files),
        approved_results=approved_results,
        rejected_complaint_ids=sorted(rejected_ids),
        pending_complaint_ids=sorted(pending_ids),
        invalid_files=invalid_files,
        missing_complaint_ids=missing_ids,
        duplicate_complaint_ids=sorted(duplicate_ids),
        unknown_complaint_ids=sorted(set(unknown_ids)),
    )
