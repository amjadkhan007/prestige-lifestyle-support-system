
import csv
from collections import Counter
from pathlib import Path
import re

from prestige_support.config import REPORTS_DIR


REPORT_FIELDS = [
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
]

PRIORITY_LEVELS = ["Critical", "High", "Medium", "Low"]


def validate_workflow_id(workflow_id):
    """Validate the workflow ID before creating report paths."""

    if (
        not isinstance(workflow_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workflow_id)
    ):
        raise ValueError("Invalid workflow ID.")


def generate_csv_report(results, output_file):
    """Generate a CSV report containing complaint-level results."""

    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(
        output_file,
        mode="w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=REPORT_FIELDS,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(results)


def generate_text_report(results, output_file, report_title):
    """Generate a readable summary and detailed TXT report."""

    output_file.parent.mkdir(parents=True, exist_ok=True)

    total = len(results)

    category_counts = Counter(
        result["category"] for result in results
    )

    priority_counts = Counter(
        result["priority"] for result in results
    )

    escalations = [
        result for result in results
        if result["escalation_required"] is True
    ]

    with open(output_file, mode="w", encoding="utf-8") as file:

        file.write(f"{report_title}\n")
        file.write("=" * len(report_title) + "\n\n")

        file.write("OVERALL SUMMARY\n")
        file.write("----------------\n")
        file.write(f"Total complaints: {total}\n")
        file.write(f"Escalations required: {len(escalations)}\n")
        file.write(
            f"Non-escalated complaints: {total - len(escalations)}\n\n"
        )

        file.write("CATEGORY BREAKDOWN\n")
        file.write("------------------\n")

        if category_counts:
            for category, count in sorted(category_counts.items()):
                file.write(f"{category}: {count}\n")
        else:
            file.write("No complaints available.\n")

        file.write("\nPRIORITY BREAKDOWN\n")
        file.write("------------------\n")

        for priority in PRIORITY_LEVELS:
            file.write(
                f"{priority}: {priority_counts.get(priority, 0)}\n"
            )

        file.write("\nESCALATIONS\n")
        file.write("-----------\n")

        if escalations:
            for result in escalations:
                file.write(
                    f"\nComplaint ID: {result['complaint_id']}\n"
                )
                file.write(f"Priority: {result['priority']}\n")
                file.write(
                    f"Reason: {result['escalation_reason'] or 'Not provided'}\n"
                )
                file.write(
                    f"Recommended resolution: "
                    f"{result['recommended_resolution']}\n"
                )
        else:
            file.write("No escalations required.\n")

        file.write("\nCOMPLAINT DETAILS\n")
        file.write("-----------------\n")

        if not results:
            file.write("No complaint results available.\n")

        for result in results:
            file.write(f"\nComplaint ID: {result['complaint_id']}\n")
            file.write(f"Category: {result['category']}\n")
            file.write(f"Priority: {result['priority']}\n")
            file.write(f"Summary: {result['complaint_summary']}\n")
            file.write(f"Customer intent: {result['customer_intent']}\n")
            file.write(
                f"Recommended resolution: "
                f"{result['recommended_resolution']}\n"
            )
            file.write(
                f"Suggested customer response: "
                f"{result['suggested_customer_response']}\n"
            )
            file.write(
                f"Escalation required: "
                f"{result['escalation_required']}\n"
            )
            file.write(f"Confidence: {result['confidence']}\n")


def generate_reports(draft_results, approved_results, workflow_id):
    """Generate CSV and TXT draft and final reports."""

    validate_workflow_id(workflow_id)

    report_paths = {}

    report_types = {
        "draft": {
            "results": draft_results,
            "title": "Prestige Lifestyle - Draft Complaint Analysis",
        },
        "final": {
            "results": approved_results,
            "title": "Prestige Lifestyle - Final Approved Complaint Analysis",
        },
    }

    for report_type, details in report_types.items():

        results = details["results"]

        output_dir = REPORTS_DIR / report_type / workflow_id

        csv_file = output_dir / "complaint_analysis.csv"
        txt_file = output_dir / "complaint_analysis.txt"

        generate_csv_report(results, csv_file)

        generate_text_report(
            results,
            txt_file,
            details["title"]
        )

        report_paths[report_type] = {
            "csv": csv_file,
            "txt": txt_file,
        }

    return report_paths
