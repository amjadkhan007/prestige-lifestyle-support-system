
import json
from datetime import datetime, timezone

from prestige_support.config import DATA_DIR, REPORTS_DIR
from prestige_support.complaints import load_and_validate_complaints
from prestige_support.prompt_generator import generate_prompts
from prestige_support.ai_result_processor import process_ai_results
from prestige_support.review_manager import (
    generate_review_files,
    process_review_files,
)
from prestige_support.report_generator import generate_reports


WORKFLOW_STATE_FILE = DATA_DIR / "workflow_state.json"

WORKFLOW_STATUSES = {
    "NOT_STARTED",
    "DATA_VALIDATED",
    "PROMPTS_GENERATED",
    "AWAITING_AI_RESPONSES",
    "AI_RESULTS_PROCESSED",
    "AWAITING_HUMAN_REVIEW",
    "REVIEW_COMPLETED",
    "REPORTS_GENERATED",
    "COMPLETED",
    "FAILED",
}


def get_current_timestamp():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def create_workflow_state(expected_complaint_ids):
    """Create and save a new workflow state."""
    timestamp = datetime.now(timezone.utc)
    workflow_id = timestamp.strftime("%Y%m%d_%H%M%S_%f")

    state = {
        "workflow_id": workflow_id,
        "status": "NOT_STARTED",
        "expected_complaint_ids": list(expected_complaint_ids),
        "created_at": timestamp.isoformat(),
        "updated_at": timestamp.isoformat(),
        "errors": [],
    }

    save_workflow_state(state)
    return state


def save_workflow_state(state):
    """Save workflow state using an atomic file replacement."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary_file = WORKFLOW_STATE_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=4)

    temporary_file.replace(WORKFLOW_STATE_FILE)


def load_workflow_state():
    """Load the previously saved workflow state."""
    if not WORKFLOW_STATE_FILE.exists():
        return None

    with open(WORKFLOW_STATE_FILE, "r", encoding="utf-8") as file:
        state = json.load(file)

    if not isinstance(state, dict):
        raise ValueError("Workflow state must be a JSON object.")

    if state.get("status") not in WORKFLOW_STATUSES:
        raise ValueError("Workflow state contains an invalid status.")

    if not isinstance(state.get("workflow_id"), str):
        raise ValueError("Workflow state contains an invalid workflow ID.")

    if not isinstance(state.get("expected_complaint_ids"), list):
        raise ValueError("Workflow state contains invalid complaint IDs.")

    return state


def update_workflow_status(state, new_status):
    """Update and persist the workflow status."""
    if new_status not in WORKFLOW_STATUSES:
        raise ValueError(f"Invalid workflow status: {new_status}")

    state["status"] = new_status
    state["updated_at"] = get_current_timestamp()

    save_workflow_state(state)
    return state


def get_valid_ai_results(state, logger):
    """Load and validate all AI results for the current workflow."""
    result = process_ai_results(
        state["expected_complaint_ids"],
        state["workflow_id"]
    )

    print(f"Response files found: {result.total_files}")
    print(f"Valid responses: {len(result.valid_results)}")
    print(f"Invalid files: {len(result.invalid_files)}")
    print(f"Duplicate complaint IDs: {len(result.duplicate_complaint_ids)}")
    print(f"Unknown complaint IDs: {len(result.unknown_complaint_ids)}")
    print(f"Missing responses: {len(result.missing_complaint_ids)}")

    if (
        result.invalid_files
        or result.missing_complaint_ids
        or result.duplicate_complaint_ids
        or result.unknown_complaint_ids
    ):
        print("\nSome AI responses still need attention.")
        print("Correct the JSON files and run the application again.")

        logger.warning(
            "AI responses incomplete for workflow %s",
            state["workflow_id"]
        )
        return None

    return result.valid_results


def run_workflow(logger):
    """Execute or resume the customer complaint workflow."""

    print("\nChecking for an existing workflow...")

    state = load_workflow_state()

    if state and state["status"] not in {"COMPLETED", "FAILED"}:
        print(f"Resuming workflow: {state['workflow_id']}")

    else:
        print("\nStep 1: Loading and validating complaints...")

        validation = load_and_validate_complaints()

        print(f"Total complaints: {validation.total_records}")
        print(f"Valid complaints: {len(validation.valid_records)}")
        print(f"Invalid complaints: {len(validation.invalid_records)}")

        if validation.errors:
            print("\nComplaint validation errors:")

            for error in validation.errors:
                print(
                    f"Row {error['row_number']}: "
                    f"{', '.join(error['messages'])}"
                )

            logger.error("Complaint validation failed")
            return

        state = create_workflow_state(
            [
                complaint["CustomerID"]
                for complaint in validation.valid_records
            ]
        )

        update_workflow_status(state, "DATA_VALIDATED")

        print("\nStep 2: Generating AI prompts...")

        generated_files = generate_prompts(
            validation.valid_records,
            state["workflow_id"]
        )

        update_workflow_status(state, "PROMPTS_GENERATED")
        update_workflow_status(state, "AWAITING_AI_RESPONSES")

        print(f"Generated {len(generated_files)} prompts.")
        print(f"Workflow ID: {state['workflow_id']}")
        print(f"Prompts location: {generated_files[0].parent}")

        logger.info(
            "Generated %s prompts for workflow %s",
            len(generated_files),
            state["workflow_id"]
        )

        print("\nWorkflow paused for manual AI analysis.")
        return

    # Step 3: Process AI responses.
    if state["status"] == "AWAITING_AI_RESPONSES":

        print("\nStep 3: Processing AI responses...")

        ai_results = get_valid_ai_results(state, logger)

        if ai_results is None:
            return

        update_workflow_status(state, "AI_RESULTS_PROCESSED")

        print("\nAll AI responses have been validated successfully.")

        logger.info(
            "Processed %s AI responses for workflow %s",
            len(ai_results),
            state["workflow_id"]
        )

    # Step 4: Generate human-review files.
    if state["status"] == "AI_RESULTS_PROCESSED":

        print("\nStep 4: Generating human-review files...")

        ai_results = get_valid_ai_results(state, logger)

        if ai_results is None:
            return

        review_files = generate_review_files(
            ai_results,
            state["workflow_id"]
        )

        update_workflow_status(state, "AWAITING_HUMAN_REVIEW")

        print(f"Generated {len(review_files)} review files.")

        if review_files:
            print(f"Review location: {review_files[0].parent}")

        logger.info(
            "Generated %s human-review files for workflow %s",
            len(review_files),
            state["workflow_id"]
        )

        print("\nWorkflow paused for human review.")
        print("Review the JSON files and update their review status.")
        return

    # Step 5: Process human reviews.
    if state["status"] == "AWAITING_HUMAN_REVIEW":

        print("\nStep 5: Processing human reviews...")

        review_result = process_review_files(
            state["workflow_id"],
            state["expected_complaint_ids"]
        )

        print(f"Review files found: {review_result.total_files}")
        print(f"Approved/modified: {len(review_result.approved_results)}")
        print(f"Rejected: {len(review_result.rejected_complaint_ids)}")
        print(f"Pending: {len(review_result.pending_complaint_ids)}")
        print(f"Invalid files: {len(review_result.invalid_files)}")
        print(f"Missing reviews: {len(review_result.missing_complaint_ids)}")
        print(f"Duplicate complaint IDs: {len(review_result.duplicate_complaint_ids)}")
        print(f"Unknown complaint IDs: {len(review_result.unknown_complaint_ids)}")

        if (
            review_result.invalid_files
            or review_result.missing_complaint_ids
            or review_result.duplicate_complaint_ids
            or review_result.unknown_complaint_ids
        ):
            print("\nSome review files need attention.")
            print("Correct the files and run the application again.")
            return

        update_workflow_status(state, "REVIEW_COMPLETED")

        logger.info(
            "Human review completed for workflow %s",
            state["workflow_id"]
        )

        print("\nHuman reviews processed successfully.")

    # Step 6: Generate draft and final reports.
    if state["status"] == "REVIEW_COMPLETED":

        print("\nStep 6: Generating reports...")

        ai_results = get_valid_ai_results(state, logger)

        if ai_results is None:
            return

        review_result = process_review_files(
            state["workflow_id"],
            state["expected_complaint_ids"]
        )

        if (
            review_result.invalid_files
            or review_result.missing_complaint_ids
            or review_result.duplicate_complaint_ids
            or review_result.unknown_complaint_ids
        ):
            print("\nReview validation failed. Reports were not generated.")
            return

        generate_reports(
            ai_results,
            review_result.approved_results,
            state["workflow_id"]
        )

        update_workflow_status(state, "REPORTS_GENERATED")

        print("\nReports generated successfully.")
        print(
            f"Draft reports: "
            f"{REPORTS_DIR / 'draft' / state['workflow_id']}"
        )
        print(
            f"Final reports: "
            f"{REPORTS_DIR / 'final' / state['workflow_id']}"
        )

        logger.info(
            "Reports generated for workflow %s",
            state["workflow_id"]
        )

    # Step 7: Complete the workflow.
    if state["status"] == "REPORTS_GENERATED":

        update_workflow_status(state, "COMPLETED")

        print("\n" + "=" * 55)
        print("Workflow completed successfully.")
        print(f"Workflow ID: {state['workflow_id']}")
        print("=" * 55)

        logger.info(
            "Workflow completed successfully: %s",
            state["workflow_id"]
        )

    elif state["status"] == "COMPLETED":
        print("\nThis workflow has already been completed.")

    elif state["status"] not in {
        "AWAITING_AI_RESPONSES",
        "AI_RESULTS_PROCESSED",
        "AWAITING_HUMAN_REVIEW",
        "REVIEW_COMPLETED",
        "REPORTS_GENERATED",
        "COMPLETED",
    }:
        print(f"\nCurrent workflow status: {state['status']}")
        print("This workflow stage has not been implemented yet.")
