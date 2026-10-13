"""Lambda triggered by S3 whenever a new receipt is uploaded.

Flow: S3 event -> Textract -> parse fields -> write to DynamoDB.
"""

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
    raise NotImplementedError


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
    raise NotImplementedError
