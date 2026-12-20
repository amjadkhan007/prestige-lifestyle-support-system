import re
from string import Template

from prestige_support.config import PROJECT_ROOT


TEMPLATE_FILE = PROJECT_ROOT / "documentation" / "prompt_template.md"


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


PROMPTS_DIR = PROJECT_ROOT / "ai_analysis" / "prompts"


def save_prompt(customer_id, prompt):
    """Save an individual complaint prompt as a text file."""

    # Keep the customer ID safe for use in a filename
    if not re.search(r"[A-Za-z0-9]", customer_id):
        raise ValueError("Customer ID must contain at least one letter or digit.")

    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", customer_id)

    # Create the prompts directory if it doesn't exist
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)

    prompt_file = PROMPTS_DIR / f"{safe_id}.txt"

    with open(prompt_file, mode="w", encoding="utf-8") as file:
        file.write(prompt)

    return prompt_file



def generate_prompts(complaints):
    """Generate and save prompts for all valid complaints."""

    template = load_prompt_template()
    generated_files = []

    for complaint in complaints:
        prompt = generate_prompt(template, complaint)

        prompt_file = save_prompt(
            complaint["CustomerID"],
            prompt
        )

        generated_files.append(prompt_file)

    return generated_files
