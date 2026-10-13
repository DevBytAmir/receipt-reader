"""Turns a raw Textract AnalyzeExpense response into the flat fields we
store. No AWS calls here, just dict parsing, tested against the fixtures
in tests/fixtures/.
"""

from typing import Optional


def extract_summary_field(expense_document: dict, field_type: str) -> Optional[str]:
    """Pulls one SummaryField's value out of an ExpenseDocument.

    SummaryFields is a list of dicts like:
        {"Type": {"Text": "VENDOR_NAME"}, "ValueDetection": {"Text": "Trader Joe's"}}

    Args:
        expense_document: one entry from ExpenseDocuments.
        field_type: the Type.Text to match, e.g. "VENDOR_NAME", "TOTAL",
            "INVOICE_RECEIPT_DATE".

    Returns:
        The field's value, or None if that type isn't present.
    """
    raise NotImplementedError


def parse_expense_response(textract_response: dict) -> dict:
    """Parses a raw analyze_expense response into our receipt shape.

    Only reads the first entry in ExpenseDocuments, we only ever upload
    one receipt per file.

    Args:
        textract_response: dict returned by
            textract_client.call_textract_analyze_expense.

    Returns:
        {
            "vendor": str or None,
            "date": str or None, (unparsed, whatever Textract detected),
            "total": float or None (plain float, DynamoDB's Decimal
                conversion happens later in ingest/handler.py),
            "raw_text": str, every detected line joined with newlines,
                used as a fallback for free-text search,
        }
    """
    raise NotImplementedError
