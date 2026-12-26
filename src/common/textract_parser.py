"""Turns a raw Textract AnalyzeExpense response into the flat fields we
store. No AWS calls here, just dict parsing, tested against the fixtures
in tests/fixtures/.
"""


def _find_value_detection(expense_document: dict, field_type: str) -> dict | None:
    """Finds one SummaryField's ValueDetection dict by Type.Text.

    Shared by extract_summary_field (plain text) and parse_expense_response's
    date handling (which also wants ValueDetection.NormalizedValue, not just
    the raw OCR text).
    """
    for field in expense_document.get("SummaryFields", []):
        type_info = field.get("Type", {})
        if type_info.get("Text") == field_type:
            return field.get("ValueDetection", {})
    return None


def extract_summary_field(expense_document: dict, field_type: str) -> str | None:
    """Pulls one SummaryField's value out of an ExpenseDocument.

    SummaryFields is a list of dicts like:
        {"Type": {"Text": "VENDOR_NAME"}, "ValueDetection": {"Text": "Trader Joe's"}}

    Args:
        expense_document: one entry from ExpenseDocuments.
        field_type: the Type.Text to match, e.g. "VENDOR_NAME", "TOTAL",
            "INVOICE_RECEIPT_DATE".

    Returns:
        The field's value, stripped of surrounding whitespace, or None if
        that type isn't present or has no text.
    """
    value_info = _find_value_detection(expense_document, field_type)
    if value_info is None:
        return None
    text = value_info.get("Text")
    return text.strip() if text else None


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
            "date": str or None, ISO "YYYY-MM-DD" when Textract could
                normalize it, otherwise whatever raw text it detected,
            "total": float or None (plain float, DynamoDB's Decimal
                conversion happens later in ingest/handler.py),
            "raw_text": str, every detected line joined with newlines,
                used as a fallback for free-text search,
        }
    """
    expense_documents = textract_response.get("ExpenseDocuments") or [{}]
    expense_document = expense_documents[0]

    vendor = extract_summary_field(expense_document, "VENDOR_NAME")
    total_text = extract_summary_field(expense_document, "TOTAL")

    # Textract fills in NormalizedValue for a date field when it can parse
    # one, as "YYYY-MM-DDTHH:MM:SS" regardless of how the receipt printed
    # it ("9/14/26", "Sep 14 2026", ...). Prefer that over the raw OCR text
    # so dates are consistent; fall back to the raw text if Textract
    # couldn't normalize it.
    date_detection = _find_value_detection(expense_document, "INVOICE_RECEIPT_DATE")
    date = None
    if date_detection is not None:
        normalized = (date_detection.get("NormalizedValue") or {}).get("Value")
        date = normalized.split("T")[0] if normalized else date_detection.get("Text")
        date = date.strip() if date else None

    total = None
    if total_text is not None:
        try:
            cleaned = (
                total_text.replace("$", "")
                .replace("€", "")
                .replace("£", "")
                .replace(",", "")
                .strip()
            )
            total = float(cleaned)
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
