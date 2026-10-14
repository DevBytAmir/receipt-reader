# this cleans up AWS's answer:

from typing import Optional

def extract_summary_field(expense_document: dict, field_type: str) -> Optional[str]:
# the expense_document = receipt in shape of dictionary. 
# field_type = label of the field we want to get. eg. "RECEIPT_DATE".
# returns value of the field if it exists, or returns None (returns "01.12.26", if looking for date).

    for field in expense_document.get("SummaryFields", []): 
    #looping through all the fields in the receipt:
        type_info = field.get("Type", {})   # e.g. {"Text": "TOTAL"}
        label = type_info.get("Text")       # e.g. "TOTAL"
        
        if label == field_type:
            value_info = field.get("ValueDetection", {})
            value = value_info.get("Text")
            # if the field_type matches the field in the receipt -returns its value.
            return value
    return None 


def parse_expense_response(textract_response: dict) -> dict:
    #returns Python dictionary with the  keys: vendor, date, total, raw_text.
    expense_documents = textract_response.get("ExpenseDocuments") or [{}]
    expense_document = expense_documents[0]

    #get all fields one by one:
    vendor = extract_summary_field(expense_document, "VENDOR_NAME")
    date = extract_summary_field(expense_document, "INVOICE_RECEIPT_DATE")
    total_text = extract_summary_field(expense_document, "TOTAL")
    total = None

    if total_text is not None:
    # makes number out of the string "total"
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
