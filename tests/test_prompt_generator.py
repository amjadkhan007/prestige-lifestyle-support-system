
from string import Template

import pytest

from prestige_support.prompt_generator import (
    generate_prompt,
    generate_prompts,
    load_prompt_template,
    save_prompt,
)


def test_load_prompt_template():
    """Test that the shared prompt template loads successfully."""

    template = load_prompt_template()

    assert isinstance(template, Template)
    assert "$customer_id" in template.template
    assert "$product" in template.template
    assert "$customer_channel" in template.template
    assert "$complaint_text" in template.template


def test_generate_prompt():
    """Test that complaint information replaces template placeholders."""

    template = load_prompt_template()

    complaint = {
        "CustomerID": "CUST999",
        "Product": "Luxury Watch",
        "CustomerChannel": "Email",
        "ComplaintText": "The watch stopped working after two days.",
    }

    prompt = generate_prompt(template, complaint)

    assert "CUST999" in prompt
    assert "Luxury Watch" in prompt
    assert "Email" in prompt
    assert "The watch stopped working after two days." in prompt

    assert "$customer_id" not in prompt
    assert "$product" not in prompt
    assert "$customer_channel" not in prompt
    assert "$complaint_text" not in prompt


def test_save_prompt(tmp_path, monkeypatch):
    """Test that an individual prompt is saved correctly."""

    import prestige_support.prompt_generator as prompt_module

    monkeypatch.setattr(prompt_module, "PROMPTS_DIR", tmp_path)

    customer_id = "CUST999"
    prompt = "This is a sample complaint analysis prompt."

    prompt_file = save_prompt(customer_id, prompt)

    assert prompt_file.exists()
    assert prompt_file.name == "CUST999.txt"
    assert prompt_file.read_text(encoding="utf-8") == prompt


def test_generate_prompts(tmp_path, monkeypatch):
    """Test generating prompts for multiple complaints."""

    import prestige_support.prompt_generator as prompt_module

    monkeypatch.setattr(prompt_module, "PROMPTS_DIR", tmp_path)

    complaints = [
        {
            "CustomerID": "CUST001",
            "Product": "Luxury Watch",
            "CustomerChannel": "Email",
            "ComplaintText": "Watch stopped working.",
        },
        {
            "CustomerID": "CUST002",
            "Product": "Leather Bag",
            "CustomerChannel": "Phone",
            "ComplaintText": "Received a damaged bag.",
        },
    ]

    generated_files = generate_prompts(complaints)

    assert len(generated_files) == 2
    assert (tmp_path / "CUST001.txt").exists()
    assert (tmp_path / "CUST002.txt").exists()

    first_prompt = (tmp_path / "CUST001.txt").read_text(encoding="utf-8")
    second_prompt = (tmp_path / "CUST002.txt").read_text(encoding="utf-8")

    assert "Luxury Watch" in first_prompt
    assert "Watch stopped working." in first_prompt

    assert "Leather Bag" in second_prompt
    assert "Received a damaged bag." in second_prompt


def test_load_prompt_template_missing_file(tmp_path, monkeypatch):
    """Test that a missing template raises FileNotFoundError."""

    import prestige_support.prompt_generator as prompt_module

    missing_file = tmp_path / "missing_template.md"

    monkeypatch.setattr(
        prompt_module,
        "TEMPLATE_FILE",
        missing_file
    )

    with pytest.raises(FileNotFoundError, match="Prompt template not found"):
        load_prompt_template()


def test_save_prompt_invalid_customer_id(tmp_path, monkeypatch):
    """Test that an invalid customer ID is rejected."""

    import prestige_support.prompt_generator as prompt_module

    monkeypatch.setattr(prompt_module, "PROMPTS_DIR", tmp_path)

    with pytest.raises(ValueError, match="Customer ID must contain"):
        save_prompt("///", "Sample prompt")

    assert not list(tmp_path.iterdir())
