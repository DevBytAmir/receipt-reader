"""GET /receipts and GET /search."""

import os

from src.common import dynamo
from src.common.http import json_response

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")
DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def lambda_handler(event, context):
    """Lists receipts a page at a time, or searches them when a vendor is given."""
    query_params = event.get("queryStringParameters") or {}

    vendor = (query_params.get("vendor") or "").strip()

    if vendor:
        items = dynamo.query_by_vendor(TABLE_NAME, vendor)

        return json_response(200, {"items": items})

    try:
        limit = int(query_params.get("limit", DEFAULT_LIMIT))
    except ValueError:
        limit = 0
    if not 1 <= limit <= MAX_LIMIT:
        return json_response(400, {"error": f"limit must be between 1 and {MAX_LIMIT}"})

    try:
        result = dynamo.list_receipts(TABLE_NAME, limit=limit, cursor=query_params.get("cursor"))
    except ValueError:
        return json_response(400, {"error": "invalid cursor"})

    return json_response(200, result)
