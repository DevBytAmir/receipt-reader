from src.common.textract_parser import extract_summary_field, parse_expense_response
from tests.conftest import load_fixture


def test_extract_summary_field_finds_vendor():
    response = load_fixture("sample_textract_response.json")
    expense_document = response["ExpenseDocuments"][0]

    value = extract_summary_field(expense_document, "VENDOR_NAME")

    assert value == "Trader Joe's"


def test_extract_summary_field_missing_type_returns_none():
    response = load_fixture("sample_textract_response.json")
    expense_document = response["ExpenseDocuments"][0]

    value = extract_summary_field(expense_document, "NOT_A_REAL_FIELD")

    assert value is None


def test_parse_expense_response_full_receipt():
    response = load_fixture("sample_textract_response.json")

    parsed = parse_expense_response(response)

    assert parsed["vendor"] == "Trader Joe's"
    assert parsed["date"] == "2026-09-14"
    assert parsed["total"] == 24.57
    assert "TOTAL" in parsed["raw_text"]


def test_parse_expense_response_missing_fields_does_not_crash():
    response = load_fixture("sample_textract_response_missing_fields.json")

    parsed = parse_expense_response(response)

    assert parsed["vendor"] == "???"
    assert parsed["date"] is None
    assert parsed["total"] is None
    assert parsed["raw_text"] != ""


def test_parse_expense_response_total_with_currency_and_commas():
    response = {
        "ExpenseDocuments": [
            {
                "SummaryFields": [
                    {
                        "Type": {"Text": "TOTAL"},
                        "ValueDetection": {"Text": "$1,180.52"},
                    }
                ],
                "Blocks": [],
            }
        ]
    }
    parsed = parse_expense_response(response)
    assert parsed["total"] == 1180.52


def test_parse_expense_response_prefers_normalized_date():
    response = {
        "ExpenseDocuments": [
            {
                "SummaryFields": [
                    {
                        "Type": {"Text": "INVOICE_RECEIPT_DATE"},
                        "ValueDetection": {
                            "Text": "Sep 14, 2026",
                            "NormalizedValue": {
                                "Value": "2026-09-14T00:00:00",
                                "Type": "DATE",
                            },
                        },
                    }
                ],
                "Blocks": [],
            }
        ]
    }
    parsed = parse_expense_response(response)
    assert parsed["date"] == "2026-09-14"


def test_parse_expense_response_falls_back_to_raw_date_text():
    response = {
        "ExpenseDocuments": [
            {
                "SummaryFields": [
                    {
                        "Type": {"Text": "INVOICE_RECEIPT_DATE"},
                        "ValueDetection": {"Text": "  totally unparseable  "},
                    }
                ],
                "Blocks": [],
            }
        ]
    }
    parsed = parse_expense_response(response)
    assert parsed["date"] == "totally unparseable"
