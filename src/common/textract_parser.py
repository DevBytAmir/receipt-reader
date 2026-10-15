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
    for field in expense_document.get("SummaryFields", []):
        type_info = field.get("Type", {})
        label = type_info.get("Text")

        if label == field_type:
            value_info = field.get("ValueDetection", {})
            return value_info.get("Text")
    return None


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
    expense_documents = textract_response.get("ExpenseDocuments") or [{}]
    expense_document = expense_documents[0]

    vendor = extract_summary_field(expense_document, "VENDOR_NAME")
    date = extract_summary_field(expense_document, "INVOICE_RECEIPT_DATE")
    total_text = extract_summary_field(expense_document, "TOTAL")

    total = None
    if total_text is not None:
        try:
            total = float(total_text)
        except ValueError:
            total = None

    lines = [
        block.get("Text", "")
        for block in expense_document.get("Blocks", [])
        if block.get("BlockType") == "LINE"
    ]
    raw_text = "\n".join(lines)

    return {
        "vendor": vendor,
        "date": date,
        "total": total,
        "raw_text": raw_text,
    }
