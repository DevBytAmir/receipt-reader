"""Data access layer for the Receipts DynamoDB table.

Every function takes the table name explicitly instead of reading it
from an environment variable, so tests can point at a fake moto table
without setting env vars.
"""

from typing import Optional

import boto3

dynamodb = boto3.resource("dynamodb")


def put_receipt(table_name: str, receipt: dict) -> None:
    """Writes one receipt item to DynamoDB.

    Args:
        table_name: the Receipts table name.
        receipt: must already contain receiptId, s3Key, vendor, date,
            total, rawText, status, createdAt. This function doesn't add
            or validate fields, just writes what it's given.

    boto3's DynamoDB resource rejects plain Python floats ("Float types
    are not supported. Use Decimal types instead."). total needs to be
    a decimal.Decimal by the time it gets here, that conversion happens
    in ingest/handler.py's build_receipt_item, not here.

    Fields with None values are omitted before writing so sparse GSI keys
    (vendor, date) are not written as DynamoDB NULL, which raises
    ValidationException because the GSI schema expects a String.
    """
    table = dynamodb.Table(table_name)
    item = {k: v for k, v in receipt.items() if v is not None}
    table.put_item(Item=item)


def get_receipt(table_name: str, receipt_id: str) -> Optional[dict]:
    """Fetches one receipt by its receiptId.

    Args:
        table_name: the Receipts table name.
        receipt_id: the receipt's primary key.

    Returns:
        The item as a dict, or None if it doesn't exist. total comes
        back as a decimal.Decimal, that's just what boto3 returns for
        DynamoDB number attributes.
    """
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

    table = dynamodb.Table(table_name)
    scan_kwargs = {"Limit": limit}

    if cursor:
        scan_kwargs["ExclusiveStartKey"] = {"receiptId": cursor}

    response = table.scan(**scan_kwargs)
    items = response.get("Items", [])
    items.sort(key=lambda item: item.get("createdAt", ""), reverse=True)

    last_evaluated_key = response.get("LastEvaluatedKey")
    next_cursor = last_evaluated_key.get("receiptId") if last_evaluated_key else None

    return {
        "items": items,
        "cursor": next_cursor
    }


def query_by_vendor(table_name: str, vendor: str) -> list:
    """Finds receipts matching a vendor name, case-insensitively.

    Scans and filters in Python rather than querying the vendor-date-index
    GSI directly: a GSI key condition needs an exact, case-sensitive match,
    and vendor names come from Textract's OCR (whatever casing a receipt
    happened to print), not something a person typing a search box can be
    expected to match exactly.

    Args:
        table_name: the Receipts table name.
        vendor: vendor name to match, any casing.

    Returns:
        Matching receipts, newest first.
    """
    table = dynamodb.Table(table_name)
    response = table.scan()
    needle = vendor.strip().lower()
    items = [
        item
        for item in response.get("Items", [])
        if item.get("vendor", "").lower() == needle
    ]
    items.sort(key=lambda item: item.get("date", ""), reverse=True)
    return items
