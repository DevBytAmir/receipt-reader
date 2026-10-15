"""Lambda triggered by S3 whenever a new receipt is uploaded.

Flow: S3 event -> Textract -> parse fields -> write to DynamoDB.
"""

from decimal import Decimal
import os
import uuid
from datetime import datetime, timezone

from src.common import dynamo
from src.common.textract_client import call_textract_analyze_expense
from src.common.textract_parser import parse_expense_response

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def build_receipt_item(s3_key: str, parsed_fields: dict) -> dict:
    """Builds the full DynamoDB item from parsed Textract fields.

    Args:
        s3_key: object key of the receipt that was just uploaded.
        parsed_fields: output of textract_parser.parse_expense_response.

    Returns:
        A dict ready for dynamo.put_receipt: receiptId, createdAt, and
        status ("PROCESSED") added on top of parsed_fields.

    parsed_fields["total"] is a plain float. DynamoDB needs a
    decimal.Decimal instead, convert with Decimal(str(total)), not
    Decimal(total) directly, that keeps float rounding errors.
    """
    total = parsed_fields.get("total")
    total_decimal = Decimal(str(total)) if total is not None else None

    raw_text = parsed_fields.get("rawText")
    if raw_text is None:
        raw_text = parsed_fields.get("raw_text", "")

    return {
        "receiptId": str(uuid.uuid4()),
        "s3Key": s3_key,
        "vendor": parsed_fields.get("vendor"),
        "date": parsed_fields.get("date"),
        "total": total_decimal,
        "rawText": raw_text,
        "status": "PROCESSED",
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }


def lambda_handler(event, context):
    """Entry point for the S3 ObjectCreated trigger.

    For each record in the S3 event:
      1. read the bucket and key
      2. call Textract via call_textract_analyze_expense
      3. parse the response with parse_expense_response
      4. build the item with build_receipt_item
      5. write it with dynamo.put_receipt

    If Textract or parsing fails for a record, write an item with
    status "FAILED" and an "error" field instead of letting the
    exception bubble up and fail the whole invocation.
    """
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = record["s3"]["object"]["key"]
        try:
            raw_response = call_textract_analyze_expense(bucket, key)
            parsed_fields = parse_expense_response(raw_response)
            item = build_receipt_item(key, parsed_fields)
        except Exception as e:
            item = {
                "receiptId": str(uuid.uuid4()),
                "s3Key": key,
                "status": "FAILED",
                "error": str(e),
                "createdAt": datetime.now(timezone.utc).isoformat(),
            }
        dynamo.put_receipt(TABLE_NAME, item)

