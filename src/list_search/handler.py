"""GET /receipts and GET /search."""

import os

from src.common import dynamo
from src.common.http import json_response

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def lambda_handler(event, context):
    """Lists receipts a page at a time, or searches them when a vendor is given."""
    query_params = event.get("queryStringParameters") or {}

    vendor = query_params.get("vendor")

    if vendor is not None:
        items = dynamo.query_by_vendor(TABLE_NAME, vendor)

        return json_response(200, {"items": items})

    raw_limit = query_params.get("limit", "20")
    cursor = query_params.get("cursor")

    try:
        limit = int(raw_limit)
        if limit < 1:
            raise ValueError
    except (TypeError, ValueError):
        return json_response(400, {"error": "limit must be a positive integer"})

    result = dynamo.list_receipts(
        TABLE_NAME,
        limit=limit,
        cursor=cursor,
    )

    return json_response(200, result)
