"""Reads and writes the Receipts table.

Each function takes the table name, so tests can point it at a moto table.
"""

import boto3

dynamodb = boto3.resource("dynamodb")


def put_receipt(table_name: str, receipt: dict) -> None:
    """Writes a receipt as given. None fields are left out: DynamoDB rejects NULL for index keys."""
    table = dynamodb.Table(table_name)
    item = {k: v for k, v in receipt.items() if v is not None}
    table.put_item(Item=item)


def get_receipt(table_name: str, receipt_id: str) -> dict | None:
    """Returns one receipt, or None if there is no such id."""
    table = dynamodb.Table(table_name)
    response = table.get_item(Key={"receiptId": receipt_id})
    return response.get("Item")


def list_receipts(table_name: str, limit: int = 20, cursor: str | None = None) -> dict:
    """Returns one page of receipts and the cursor for the next page, or None at the end."""

    table = dynamodb.Table(table_name)
    scan_kwargs = {"Limit": limit}

    if cursor:
        scan_kwargs["ExclusiveStartKey"] = {"receiptId": cursor}

    response = table.scan(**scan_kwargs)
    items = response.get("Items", [])
    items.sort(key=lambda item: item.get("createdAt", ""), reverse=True)

    last_evaluated_key = response.get("LastEvaluatedKey")
    next_cursor = last_evaluated_key.get("receiptId") if last_evaluated_key else None

    return {"items": items, "cursor": next_cursor}


def query_by_vendor(table_name: str, vendor: str) -> list:
    """Finds receipts by vendor name in any casing, newest first."""
    table = dynamodb.Table(table_name)
    response = table.scan()
    needle = vendor.strip().lower()
    items = [item for item in response.get("Items", []) if item.get("vendor", "").lower() == needle]
    items.sort(key=lambda item: item.get("date", ""), reverse=True)
    return items
