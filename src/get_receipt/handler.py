"""API Gateway handler for GET /receipts/{id}."""

import json
import os

from src.common import dynamo

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def lambda_handler(event, context):
    """Looks up one receipt by the {id} path parameter.

    Read the id from event["pathParameters"]["id"], fetch it with
    dynamo.get_receipt, return it as JSON.

    Returns:
        API Gateway proxy response: {"statusCode": int, "body": "<json>"}
        200 with the receipt if found, 404 with {"error": "receipt not
        found"} if not.

    dynamo.get_receipt returns total as a decimal.Decimal, and
    json.dumps can't serialize that on its own. Pass a default=
    function that converts Decimal to float.
    """
    raise NotImplementedError
