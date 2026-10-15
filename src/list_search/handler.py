"""API Gateway handler for GET /receipts and GET /search."""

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


CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "GET,OPTIONS",
}


def lambda_handler(event, context):
    """Lists receipts, or searches by vendor.

    Read query params from event["queryStringParameters"] (this is None
    when there are none, not an empty dict, check for that).

    - no "vendor" param: call dynamo.list_receipts, pass "limit" and
      "cursor" through if present.
    - "vendor" param present: call dynamo.query_by_vendor instead.

    Returns:
        API Gateway proxy response: {"statusCode": int, "body": "<json>"}
        body is {"items": [...], "cursor": str or None} for the list
        case, {"items": [...]} for the vendor search case.

    Items coming back from DynamoDB have total as a decimal.Decimal,
    same json.dumps default= fix as get_receipt's handler.
    """
    query_params = event.get("queryStringParameters") or {}

    vendor = query_params.get("vendor")

    if vendor is not None:
        items = dynamo.query_by_vendor(TABLE_NAME, vendor)

        return {
            "statusCode": 200,
            "headers": CORS_HEADERS,
            "body": json.dumps({"items": items}, default=_json_default),
        }

    raw_limit = query_params.get("limit", "20")
    cursor = query_params.get("cursor")

    try:
        limit = int(raw_limit)
        if limit < 1:
            raise ValueError
    except (TypeError, ValueError):
        return {
            "statusCode": 400,
            "headers": CORS_HEADERS,
            "body": json.dumps({"error": "limit must be a positive integer"}),
        }

    result = dynamo.list_receipts(
        TABLE_NAME,
        limit=limit,
        cursor=cursor,
    )

    return {
        "statusCode": 200,
        "headers": CORS_HEADERS,
        "body": json.dumps(result, default=_json_default),
    }
