"""Reads and writes the Receipts table.

Each function takes the table name, so tests can point it at a moto table.
"""

import base64
import json

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")


# Every receipt carries the same listKey, so the created-at-index holds them all
# in one partition sorted by createdAt, which is what lets the list run newest first.
LIST_KEY = "RECEIPT"
LIST_INDEX = "created-at-index"


def put_receipt(table_name: str, receipt: dict) -> None:
    """Writes a receipt, leaving out None fields, and adds the listKey the list index needs."""
    table = dynamodb.Table(table_name)
    item = {k: v for k, v in receipt.items() if v is not None}
    item["listKey"] = LIST_KEY
    table.put_item(Item=item)


def get_receipt(table_name: str, receipt_id: str) -> dict | None:
    """Returns one receipt, or None if there is no such id."""
    table = dynamodb.Table(table_name)
    response = table.get_item(Key={"receiptId": receipt_id})
    return response.get("Item")


def encode_cursor(last_key: dict) -> str:
    """Turns DynamoDB's LastEvaluatedKey into an opaque cursor for the next page."""
    return base64.urlsafe_b64encode(json.dumps(last_key).encode()).decode()


def decode_cursor(cursor: str) -> dict:
    """Reads a cursor from encode_cursor back, raising ValueError for anything else."""
    try:
        last_key = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    except (ValueError, TypeError) as e:
        raise ValueError("invalid cursor") from e
    if not isinstance(last_key, dict) or set(last_key) != {"receiptId", "listKey", "createdAt"}:
        raise ValueError("invalid cursor")
    return last_key


def list_receipts(table_name: str, limit: int = 20, cursor: str | None = None) -> dict:
    """Returns one page of receipts, newest first, and the cursor for the next page or None."""
    table = dynamodb.Table(table_name)
    query_kwargs = {
        "IndexName": LIST_INDEX,
        "KeyConditionExpression": Key("listKey").eq(LIST_KEY),
        "ScanIndexForward": False,
        "Limit": limit,
    }
    if cursor:
        query_kwargs["ExclusiveStartKey"] = decode_cursor(cursor)

    response = table.query(**query_kwargs)
    last_key = response.get("LastEvaluatedKey")
    return {
        "items": response.get("Items", []),
        "cursor": encode_cursor(last_key) if last_key else None,
    }


def query_by_vendor(table_name: str, vendor: str) -> list:
    """Finds receipts whose vendor name contains the search, in any casing, newest first.

    Textract reads vendor names in whatever casing and length the receipt printed,
    so this scans every page of the table and matches in Python instead of using a
    key condition, which would need the exact name.
    """
    table = dynamodb.Table(table_name)
    needle = vendor.strip().lower()
    scan_kwargs = {}
    items = []
    while True:
        response = table.scan(**scan_kwargs)
        items += [item for item in response["Items"] if needle in item.get("vendor", "").lower()]
        if "LastEvaluatedKey" not in response:
            break
        scan_kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    items.sort(key=lambda item: item.get("date", ""), reverse=True)
    return items
