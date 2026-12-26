"""GET /receipts/{id}."""

import os

from src.common import dynamo
from src.common.http import json_response

TABLE_NAME = os.environ.get("RECEIPTS_TABLE_NAME", "")


def lambda_handler(event, context):
    """Returns the receipt, 400 without an id, or 404 if it does not exist."""
    path_parameters = event.get("pathParameters") or {}
    receipt_id = path_parameters.get("id")

    if not receipt_id:
        return json_response(400, {"error": "receipt id is required"})

    receipt = dynamo.get_receipt(TABLE_NAME, receipt_id)

    if receipt is None:
        return json_response(404, {"error": "receipt not found"})

    return json_response(200, receipt)
