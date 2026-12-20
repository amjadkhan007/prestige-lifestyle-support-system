
import json
from datetime import datetime, timezone

from prestige_support.config import DATA_DIR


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

    with open(
        WORKFLOW_STATE_FILE,
        "r",
        encoding="utf-8"
    ) as file:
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
