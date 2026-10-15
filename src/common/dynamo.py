"""Data access layer for the Receipts DynamoDB table.

Every function takes the table name explicitly instead of reading it
from an environment variable, so tests can point at a fake moto table
without setting env vars.
"""

from typing import Optional

import boto3
from boto3.dynamodb.conditions import Key
 
dynamodb = boto3.resource("dynamodb")


def put_receipt(table_name: str, receipt: dict) -> None:


    """Inserts a receipt into the Receipts table."""
    table = dynamodb.Table(table_name)
    table.put_item(Item=receipt)


def get_receipt(table_name: str, receipt_id: str) -> Optional[dict]:
    """Gets a receipt from the Receipts table."""

    table = dynamodb.Table(table_name)
    response = table.get_item(Key={"receiptId": receipt_id})
    return response.get("Item")


def list_receipts(table_name: str, limit: int = 20, cursor: Optional[str] = None) -> dict:
    """Returns a page of receipts, most recently created first.

    Args:
        table_name: the Receipts table name.
        limit: max items to return.
        cursor: pagination token from a previous call's "cursor", or
            None to start from the beginning.

    Returns:
        {"items": [...], "cursor": str or None}. cursor is None once
        there are no more pages.
    """
    raise NotImplementedError


def query_by_vendor(table_name: str, vendor: str) -> list:
    """Queries the vendor-date-index GSI for one vendor's receipts.

    Args:
        table_name: the Receipts table name.
        vendor: exact vendor name to match.

    Returns:
        Matching receipts, newest first.
    """
    raise NotImplementedError
