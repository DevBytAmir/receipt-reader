"""GET /receipts and GET /search."""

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
    """Lists receipts a page at a time, or searches them when a vendor is given."""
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
