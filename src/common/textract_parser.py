"""Turns a Textract AnalyzeExpense response into the fields we store."""


def _find_value_detection(expense_document: dict, field_type: str) -> dict | None:
    """Returns the ValueDetection of the first summary field of this type."""
    for field in expense_document.get("SummaryFields", []):
        type_info = field.get("Type", {})
        if type_info.get("Text") == field_type:
            return field.get("ValueDetection", {})
    return None


def extract_summary_field(expense_document: dict, field_type: str) -> str | None:
    """Returns the text of one summary field, such as VENDOR_NAME or TOTAL, or None."""
    value_info = _find_value_detection(expense_document, field_type)
    if value_info is None:
        return None
    text = value_info.get("Text")
    return text.strip() if text else None


def parse_expense_response(textract_response: dict) -> dict:
    """Returns vendor, date (YYYY-MM-DD when Textract can normalize it), total and raw_text."""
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
