
import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_FILE = PROJECT_ROOT / "data" / "customer_complaints.csv"


PRIORITY_ORDER = {
    "High": 3,
    "Medium": 2,
    "Low": 1,
}


RECURRING_ISSUES = {
    "Product quality and defects": [
        "damaged", "defect", "broken", "malfunction",
        "stitching", "scratches", "discoloration",
    ],
    "Delivery and shipment problems": [
        "delivery", "delayed", "overdue", "shipment",
        "tracking", "delivered", "package",
    ],
    "Payment and refund problems": [
        "payment", "charged", "charge", "refund",
        "deducted", "billing",
    ],
    "Customer service delays": [
        "support", "response", "contacted", "reply",
        "instructions", "unanswered",
    ],
    "Order management problems": [
        "order history", "order confirmation",
        "checkout", "incorrect address", "wrong model",
    ],
}


ACTION_PLANS = {
    "Product quality and defects":
        "Strengthen product inspection, packaging checks and supplier quality monitoring.",
    "Delivery and shipment problems":
        "Improve shipment tracking, delivery verification and coordination with delivery partners.",
    "Payment and refund problems":
        "Introduce payment reconciliation checks and monitor refund processing times.",
    "Customer service delays":
        "Monitor support response times and introduce tracking for unresolved customer requests.",
    "Order management problems":
        "Improve order confirmation, address verification and order synchronization.",
}


def load_dataset():
    with open(DATA_FILE, "r", encoding="utf-8-sig", newline="") as file:
        records = list(csv.DictReader(file))

    if not records:
        raise ValueError("The customer dataset is empty.")

    return records


def load_ai_results(workflow_id):
    response_dir = (
        PROJECT_ROOT / "ai_analysis" / "responses" / workflow_id
    )

    results = []

    if not response_dir.exists():
        raise FileNotFoundError(
            f"AI response directory not found: {response_dir}"
        )

    for file_path in sorted(response_dir.glob("*.json")):
        with open(file_path, "r", encoding="utf-8") as file:
            result = json.load(file)

        results.append(result)

    if not results:
        raise ValueError("No AI response files were found.")

    return results


def load_review_status(workflow_id):
    review_dir = (
        PROJECT_ROOT / "ai_analysis" / "reviews" / workflow_id
    )

    statuses = Counter()

    if review_dir.exists():
        for file_path in review_dir.glob("*.json"):
            try:
                with open(file_path, "r", encoding="utf-8") as file:
                    record = json.load(file)

                status = record.get("review", {}).get(
                    "status", "UNKNOWN"
                )
                statuses[status] += 1

            except (json.JSONDecodeError, OSError):
                statuses["INVALID"] += 1

    return statuses


def count_categories(records, field):
    return Counter(
        record.get(field, "Unknown").strip()
        for record in records
    )


def count_priorities(records, field):
    return Counter(
        record.get(field, "Unknown").strip()
        for record in records
    )


def identify_recurring_issues(records):
    findings = []

    for issue, keywords in RECURRING_ISSUES.items():
        matching_ids = []

        for record in records:
            text = record.get("ComplaintText", "").lower()

            if any(keyword in text for keyword in keywords):
                matching_ids.append(record.get("CustomerID", "Unknown"))

        if matching_ids:
            findings.append((issue, matching_ids))

    return sorted(findings, key=lambda item: len(item[1]), reverse=True)


def identify_critical_complaints(ai_results):
    sorted_results = sorted(
        ai_results,
        key=lambda result: (
            result.get("escalation_required") is True,
            PRIORITY_ORDER.get(result.get("priority"), 0),
            result.get("confidence", 0),
        ),
        reverse=True,
    )

    return sorted_results[:3]


def generate_report(workflow_id):
    records = load_dataset()
    ai_results = load_ai_results(workflow_id)
    review_status = load_review_status(workflow_id)

    dataset_ids = {
        record.get("CustomerID") for record in records
    }

    ai_results = [
        result for result in ai_results
        if result.get("complaint_id") in dataset_ids
    ]

    if not ai_results:
        raise ValueError(
            "No AI results match the customer dataset."
        )

    dataset_categories = count_categories(records, "QueryCategory")
    dataset_priorities = count_priorities(records, "ComplaintPriority")

    ai_categories = count_categories(ai_results, "category")
    ai_priorities = count_priorities(ai_results, "priority")

    recurring_issues = identify_recurring_issues(records)
    critical_complaints = identify_critical_complaints(ai_results)

    output_dir = (
        PROJECT_ROOT / "reports" / "management" / workflow_id
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    report = []

    report.append("# Prestige Lifestyle - Management Report")
    report.append("")
    report.append(f"Workflow ID: {workflow_id}")
    report.append(
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    report.append("\n## 1. Overall Summary")
    report.append(f"- Total customer complaints: {len(records)}")
    report.append(f"- AI analyses available: {len(ai_results)}")
    report.append(
        f"- Escalations identified by AI: "
        f"{sum(r.get('escalation_required') is True for r in ai_results)}"
    )

    report.append("\n## 2. Original Dataset Statistics")

    report.append("\n### Category Distribution")
    for category, count in dataset_categories.most_common():
        report.append(f"- {category}: {count}")

    report.append("\n### Priority Distribution")
    for priority in ["High", "Medium", "Low"]:
        report.append(
            f"- {priority}: {dataset_priorities.get(priority, 0)}"
        )

    report.append("\n## 3. AI Classification Statistics")

    report.append("\n### AI Category Distribution")
    for category, count in ai_categories.most_common():
        report.append(f"- {category}: {count}")

    report.append("\n### AI Priority Distribution")
    for priority in ["High", "Medium", "Low"]:
        report.append(
            f"- {priority}: {ai_priorities.get(priority, 0)}"
        )

    report.append(
        "\n### Classification Observations\n"
        "The original dataset contains predefined categories and "
        "priorities, while AI independently interprets complaint text. "
        "Differences in category names and priority distributions "
        "should be investigated. This report compares distributions; "
        "it does not claim a record-by-record Python classification."
    )

    report.append("\n## 4. Three Critical Complaints")

    for index, result in enumerate(critical_complaints, start=1):
        report.append(
            f"\n### {index}. {result.get('complaint_id')}"
        )
        report.append(f"- Category: {result.get('category')}")
        report.append(f"- Priority: {result.get('priority')}")
        report.append(
            f"- Escalation required: "
            f"{result.get('escalation_required')}"
        )
        report.append(
            f"- Summary: {result.get('complaint_summary')}"
        )
        report.append(
            f"- Recommended resolution: "
            f"{result.get('recommended_resolution')}"
        )

    report.append("\n## 5. Recurring Customer Concerns")

    for issue, customer_ids in recurring_issues:
        report.append(
            f"\n- **{issue}:** {len(customer_ids)} matching complaints "
            f"({', '.join(customer_ids)})"
        )

    report.append(
        "\nNote: Recurring concerns are identified through predefined "
        "Python keyword rules. One complaint may match more than one "
        "concern, so these counts are not mutually exclusive."
    )

    report.append("\n## 6. AI Recommendations")

    for result in ai_results:
        recommendation = result.get("recommended_resolution", "")

        if recommendation:
            report.append(
                f"\n- **{result.get('complaint_id')}:** {recommendation}"
            )

    report.append("\n## 7. Suggested Management Action Plan")

    for issue, customer_ids in recurring_issues:
        action = ACTION_PLANS.get(issue)

        if action:
            report.append(f"\n- **{issue}:** {action}")

    report.append("\n## 8. Human Review Status")

    for status in [
        "APPROVED", "MODIFIED", "REJECTED", "PENDING",
        "UNKNOWN", "INVALID"
    ]:
        if review_status.get(status, 0):
            report.append(
                f"- {status}: {review_status[status]}"
            )

    report.append(
        "\nOnly approved or modified recommendations should be "
        "included in customer-facing final reports. Pending and "
        "rejected recommendations must not be treated as approved."
    )

    report.append("\n## 9. Validation and Limitations")
    report.append(
        "- AI results are matched against the original dataset using "
        "customer IDs."
    )
    report.append(
        "- AI categories and priorities are compared with the original "
        "dataset distributions."
    )
    report.append(
        "- Recurring issues are detected using Python keyword rules, "
        "not a separate AI clustering process."
    )
    report.append(
        "- AI-generated recommendations require human verification "
        "before being shared with customers."
    )
    report.append(
        "- This report does not independently establish the factual "
        "accuracy of every AI recommendation."
    )

    report.append("\n## 10. Conclusion")
    report.append(
        "The combined Python and AI workflow provides management with "
        "an overview of complaint categories, priority levels, critical "
        "cases and recurring concerns. Human review remains essential "
        "for responsible customer support decisions."
    )

    output_file = output_dir / "management_report.md"
    output_file.write_text("\n".join(report), encoding="utf-8")

    print("\nManagement report generated successfully.")
    print(f"Dataset complaints: {len(records)}")
    print(f"AI analyses: {len(ai_results)}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the customer support management report."
    )
    parser.add_argument(
        "--workflow-id",
        required=True,
        help="The workflow ID containing the AI responses."
    )

    args = parser.parse_args()

    try:
        generate_report(args.workflow_id)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error generating management report: {error}")
        raise SystemExit(1)
