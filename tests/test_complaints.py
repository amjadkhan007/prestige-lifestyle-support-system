import pytest

import prestige_support.complaints as complaints_module


def test_load_complaints():
    complaints = complaints_module.load_complaints()

    assert isinstance(complaints, list)
    assert len(complaints) == 20

    assert set(complaints[0].keys()) == complaints_module.REQUIRED_COLUMNS


def test_load_complaints_missing_columns(tmp_path, monkeypatch):
    # Create a temporary CSV with missing required columns
    csv_file = tmp_path / "invalid_complaints.csv"
    csv_file.write_text(
        "CustomerID,CustomerName,Product\n"
        "CUST001,John,Product A\n",
        encoding="utf-8",
    )

    # Replace the actual CSV path with our temporary file
    monkeypatch.setattr(
        complaints_module,
        "COMPLAINTS_FILE",
        csv_file,
    )

    # Verify that missing columns raise a ValueError
    with pytest.raises(ValueError, match="missing required columns"):
        complaints_module.load_complaints()


def test_validate_complaints_valid_record():
    complaint = {
        "CustomerID": "CUST001",
        "CustomerName": "John",
        "Product": "Product A",
        "QueryCategory": "Delivery",
        "ComplaintPriority": "High",
        "CustomerChannel": "Email",
        "ComplaintText": "My delivery is delayed.",
    }

    result = complaints_module.validate_complaints([complaint])

    assert result.total_records == 1
    assert len(result.valid_records) == 1
    assert len(result.invalid_records) == 0
    assert len(result.errors) == 0


def test_validate_complaints_empty_field():
    complaint = {
        "CustomerID": "CUST001",
        "CustomerName": "John",
        "Product": "Product A",
        "QueryCategory": "Delivery",
        "ComplaintPriority": "High",
        "CustomerChannel": "Email",
        "ComplaintText": "",
    }

    result = complaints_module.validate_complaints([complaint])

    assert len(result.valid_records) == 0
    assert len(result.invalid_records) == 1
    assert "ComplaintText is empty" in result.errors[0]["messages"]


def test_validate_complaints_duplicate_customer_ids():
    complaints = [
        {
            "CustomerID": "CUST001",
            "CustomerName": "John",
            "Product": "Product A",
            "QueryCategory": "Delivery",
            "ComplaintPriority": "High",
            "CustomerChannel": "Email",
            "ComplaintText": "Delayed delivery.",
        },
        {
            "CustomerID": "CUST001",
            "CustomerName": "Sarah",
            "Product": "Product B",
            "QueryCategory": "Refund",
            "ComplaintPriority": "Medium",
            "CustomerChannel": "Phone",
            "ComplaintText": "Refund not received.",
        },
    ]

    result = complaints_module.validate_complaints(complaints)

    assert len(result.valid_records) == 0
    assert len(result.invalid_records) == 2
    assert len(result.errors) == 2


def test_validate_complaints_none_value():
    complaint = {
        "CustomerID": "CUST001",
        "CustomerName": "John",
        "Product": "Product A",
        "QueryCategory": "Delivery",
        "ComplaintPriority": "High",
        "CustomerChannel": "Email",
        "ComplaintText": None,
    }

    result = complaints_module.validate_complaints([complaint])

    assert len(result.valid_records) == 0
    assert len(result.invalid_records) == 1
    assert "ComplaintText is empty" in result.errors[0]["messages"]


def test_validate_actual_complaints_dataset():
    complaints = complaints_module.load_complaints()

    result = complaints_module.validate_complaints(complaints)

    assert result.total_records == 20
    assert result.total_records == (
        len(result.valid_records) + len(result.invalid_records)
    )


def test_load_and_validate_complaints():
    result = complaints_module.load_and_validate_complaints()

    assert result.total_records == 20
    assert len(result.valid_records) == 20
    assert len(result.invalid_records) == 0
    assert len(result.errors) == 0


def test_validate_complaints_none_customer_id():
    complaint = {
        "CustomerID": None,
        "CustomerName": "John",
        "Product": "Product A",
        "QueryCategory": "Delivery",
        "ComplaintPriority": "High",
        "CustomerChannel": "Email",
        "ComplaintText": "My delivery is delayed.",
    }

    result = complaints_module.validate_complaints([complaint])

    assert len(result.valid_records) == 0
    assert len(result.invalid_records) == 1
    assert "CustomerID is empty" in result.errors[0]["messages"]


def test_load_complaints_empty_csv(tmp_path, monkeypatch):
    # Create a CSV with valid headers but no complaint records
    csv_file = tmp_path / "empty_complaints.csv"
    csv_file.write_text(
        "CustomerID,CustomerName,Product,QueryCategory,"
        "ComplaintPriority,CustomerChannel,ComplaintText\n",
        encoding="utf-8",
    )

    # Replace the actual CSV path with the temporary file
    monkeypatch.setattr(
        complaints_module,
        "COMPLAINTS_FILE",
        csv_file,
    )

    # Verify that an empty CSV raises a ValueError
    with pytest.raises(ValueError, match="contains no records"):
        complaints_module.load_complaints()