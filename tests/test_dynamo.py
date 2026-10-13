from decimal import Decimal

from src.common.dynamo import get_receipt, list_receipts, put_receipt, query_by_vendor

SAMPLE_RECEIPT = {
    "receiptId": "11111111-1111-1111-1111-111111111111",
    "s3Key": "raw/receipt-1.jpg",
    "vendor": "Trader Joe's",
    "date": "2026-09-14",
    "total": Decimal("24.57"),
    "rawText": "Trader Joe's\nTOTAL 24.57",
    "status": "PROCESSED",
    "createdAt": "2026-09-14T12:00:00Z",
}


def test_put_then_get_receipt(receipts_table):
    put_receipt(receipts_table, SAMPLE_RECEIPT)

    result = get_receipt(receipts_table, SAMPLE_RECEIPT["receiptId"])

    assert result["vendor"] == "Trader Joe's"
    assert result["total"] == Decimal("24.57")


def test_get_receipt_missing_returns_none(receipts_table):
    result = get_receipt(receipts_table, "does-not-exist")

    assert result is None


def test_list_receipts_returns_items(receipts_table):
    put_receipt(receipts_table, SAMPLE_RECEIPT)

    result = list_receipts(receipts_table)

    assert len(result["items"]) == 1
    assert result["items"][0]["receiptId"] == SAMPLE_RECEIPT["receiptId"]


def test_query_by_vendor_matches_exact_vendor(receipts_table):
    put_receipt(receipts_table, SAMPLE_RECEIPT)
    other_receipt = {**SAMPLE_RECEIPT, "receiptId": "2222", "vendor": "Costco"}
    put_receipt(receipts_table, other_receipt)

    result = query_by_vendor(receipts_table, "Trader Joe's")

    assert len(result) == 1
    assert result[0]["vendor"] == "Trader Joe's"
