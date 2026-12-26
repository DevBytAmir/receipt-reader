"""Runs on every upload: Textract reads the receipt and the result goes into DynamoDB."""

import os
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from urllib.parse import unquote_plus

from src.common import dynamo
from src.common.textract_client import call_textract_analyze_expense
from src.common.textract_parser import parse_expense_response

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def receipt_id_for(s3_key: str) -> str:
    """Returns the id that /upload-url put in the key, or a new one for a key it didn't make."""
    stem = s3_key.rsplit("/", 1)[-1].split(".", 1)[0]
    try:
        return str(uuid.UUID(stem))
    except ValueError:
        return str(uuid.uuid4())


def build_receipt_item(s3_key: str, parsed_fields: dict) -> dict:
    """Builds the DynamoDB item. The total goes through str into a Decimal, keeping its digits."""
    total = parsed_fields.get("total")
    total_decimal = Decimal(str(total)) if total is not None else None

    raw_text = parsed_fields.get("rawText")
    if raw_text is None:
        raw_text = parsed_fields.get("raw_text", "")

    return {
        "receiptId": receipt_id_for(s3_key),
        "s3Key": s3_key,
        "vendor": parsed_fields.get("vendor"),
        "date": parsed_fields.get("date"),
        "total": total_decimal,
        "rawText": raw_text,
        "status": "PROCESSED",
        "createdAt": datetime.now(UTC).isoformat(),
    }


def lambda_handler(event, context):
    """Stores one item per uploaded file, marked FAILED if Textract or parsing fails."""
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        # S3 events carry the key URL-encoded, with spaces as "+".
        key = unquote_plus(record["s3"]["object"]["key"])
        try:
            raw_response = call_textract_analyze_expense(bucket, key)
            parsed_fields = parse_expense_response(raw_response)
            item = build_receipt_item(key, parsed_fields)
        except Exception as e:
            item = {
                "receiptId": receipt_id_for(key),
                "s3Key": key,
                "status": "FAILED",
                "error": str(e),
                "createdAt": datetime.now(UTC).isoformat(),
            }
        dynamo.put_receipt(TABLE_NAME, item)
