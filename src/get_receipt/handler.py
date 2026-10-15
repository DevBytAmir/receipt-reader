"""API Gateway handler for GET /receipts/{id}."""

import json
import os
from decimal import Decimal

from src.common import dynamo

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def _json_default(value):
    """Convert DynamoDB Decimal values into JSON-compatible numbers."""
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def lambda_handler(event, context):
    """Look up one receipt by its ID and return an API Gateway response."""
    path_parameters = event.get("pathParameters") or {}
    receipt_id = path_parameters.get("id")

    if not receipt_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "receipt id is required"}),
        }

    receipt = dynamo.get_receipt(TABLE_NAME, receipt_id)

    if receipt is None:
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "receipt not found"}),
        }

    return {
        "statusCode": 200,
        "body": json.dumps(receipt, default=_json_default),
    }
