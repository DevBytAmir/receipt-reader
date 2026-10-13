"""API Gateway handler for GET /receipts and GET /search."""

import json
import os

from src.common import dynamo

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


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
    raise NotImplementedError
