
import re
from string import Template

from prestige_support.config import PROJECT_ROOT


TEMPLATE_FILE = PROJECT_ROOT / "documentation" / "prompt_template.md"
PROMPTS_DIR = PROJECT_ROOT / "ai_analysis" / "prompts"


def validate_workflow_id(workflow_id):
    """Validate the workflow ID before creating directories."""

    if (
        not isinstance(workflow_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workflow_id)
    ):
        raise ValueError("Invalid workflow ID.")


def load_prompt_template():
    """Load the shared prompt template from the documentation directory."""

    if not TEMPLATE_FILE.exists():
        raise FileNotFoundError(
            f"Prompt template not found: {TEMPLATE_FILE}"
        )

    with open(TEMPLATE_FILE, mode="r", encoding="utf-8") as file:
        return Template(file.read())


def generate_prompt(template, complaint):
    """Generate a complaint-specific prompt from the shared template."""

    return template.substitute(
        customer_id=complaint["CustomerID"],
        product=complaint["Product"],
        customer_channel=complaint["CustomerChannel"],
        complaint_text=complaint["ComplaintText"],
    )


def save_prompt(customer_id, prompt, workflow_id):
    """Save an individual prompt inside its workflow directory."""

    validate_workflow_id(workflow_id)

    if not isinstance(customer_id, str) or not re.search(
        r"[A-Za-z0-9]", customer_id
    ):
        raise ValueError(
            "Customer ID must contain at least one letter or digit."
        )

    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", customer_id)

    workflow_dir = PROMPTS_DIR / workflow_id
    workflow_dir.mkdir(parents=True, exist_ok=True)

    prompt_file = workflow_dir / f"{safe_id}.txt"

    with open(prompt_file, mode="w", encoding="utf-8") as file:
        file.write(prompt)

    return prompt_file


def generate_prompts(complaints, workflow_id):
    """Generate and save prompts for all valid complaints in a workflow."""

    validate_workflow_id(workflow_id)

    template = load_prompt_template()
    generated_files = []

    for complaint in complaints:
        prompt = generate_prompt(template, complaint)

        prompt_file = save_prompt(
            complaint["CustomerID"],
            prompt,
            workflow_id
        )

        generated_files.append(prompt_file)

    return generated_files
