"""GET /receipts/{id}."""

import json
import os
from decimal import Decimal

from src.common import dynamo

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def _json_default(value):
    """Turns DynamoDB Decimals into numbers for JSON."""
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "GET,OPTIONS",
}


def lambda_handler(event, context):
    """Returns the receipt, 400 without an id, or 404 if it does not exist."""
    path_parameters = event.get("pathParameters") or {}
    receipt_id = path_parameters.get("id")

    if not receipt_id:
        return {
            "statusCode": 400,
            "headers": CORS_HEADERS,
            "body": json.dumps({"error": "receipt id is required"}),
        }

    receipt = dynamo.get_receipt(TABLE_NAME, receipt_id)

    if receipt is None:
        return {
            "statusCode": 404,
            "headers": CORS_HEADERS,
            "body": json.dumps({"error": "receipt not found"}),
        }

    return {
        "statusCode": 200,
        "headers": CORS_HEADERS,
        "body": json.dumps(receipt, default=_json_default),
    }
