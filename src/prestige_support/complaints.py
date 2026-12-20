import csv
from collections import Counter
from dataclasses import dataclass

from prestige_support.config import COMPLAINTS_FILE


REQUIRED_COLUMNS = {
    "CustomerID",
    "CustomerName",
    "Product",
    "QueryCategory",
    "ComplaintPriority",
    "CustomerChannel",
    "ComplaintText",
}


@dataclass
class ComplaintValidationResult:
    """Store complaint data validation results."""

    total_records: int
    valid_records: list[dict]
    invalid_records: list[dict]
    errors: list[dict]


def load_complaints():
    """Load customer complaints from the CSV file."""

    with open(COMPLAINTS_FILE, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        # Validate CSV column headers
        actual_columns = set(reader.fieldnames or [])
        missing_columns = REQUIRED_COLUMNS - actual_columns

        if missing_columns:
            raise ValueError(
                f"CSV is missing required columns: {sorted(missing_columns)}"
            )

        complaints = list(reader)
        
        if not complaints:
            raise ValueError("The complaints CSV file contains no records.")

    return complaints


def validate_complaints(complaints):
    """Validate individual complaint records."""

    valid_records = []
    invalid_records = []
    errors = []

    # Count occurrences of each non-empty CustomerID
    customer_ids = [
        (complaint.get("CustomerID") or "").strip()
        for complaint in complaints
        if (complaint.get("CustomerID") or "").strip()
    ]

    id_counts = Counter(customer_ids)

    for row_number, complaint in enumerate(complaints, start=2):
        record_errors = []

        # Check required fields for empty values
        for column in REQUIRED_COLUMNS:
            value = complaint.get(column)

            if not (value or "").strip():
                record_errors.append(f"{column} is empty")

        # Check for duplicate CustomerID
        customer_id = (complaint.get("CustomerID") or "").strip()

        if customer_id and id_counts[customer_id] > 1:
            record_errors.append(f"Duplicate CustomerID: {customer_id}")

        if record_errors:
            invalid_records.append({
                "row_number": row_number,
                "complaint": complaint,
                "errors": record_errors,
            })

            errors.append({
                "row_number": row_number,
                "customer_id": customer_id,
                "messages": record_errors,
            })
        else:
            valid_records.append(complaint)

    return ComplaintValidationResult(
        total_records=len(complaints),
        valid_records=valid_records,
        invalid_records=invalid_records,
        errors=errors,
    )


def load_and_validate_complaints():
    """Load complaints and validate their records."""

    complaints = load_complaints()

    result = validate_complaints(complaints)

    return result