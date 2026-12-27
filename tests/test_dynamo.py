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


def test_query_by_vendor_is_case_insensitive(receipts_table):
    put_receipt(receipts_table, SAMPLE_RECEIPT)
    other_receipt = {**SAMPLE_RECEIPT, "receiptId": "2222", "vendor": "Costco"}
    put_receipt(receipts_table, other_receipt)

    result = query_by_vendor(receipts_table, "  trader joe's  ")

    assert len(result) == 1
    assert result[0]["vendor"] == "Trader Joe's"


def test_put_receipt_with_none_fields_omits_them_for_gsi(receipts_table):
    item_with_none = {
        "receiptId": "33333333-3333-3333-3333-333333333333",
        "s3Key": "raw/receipt-none.jpg",
        "vendor": None,
        "date": None,
        "total": None,
        "rawText": "",
        "status": "PROCESSED",
        "createdAt": "2026-09-14T12:00:00Z",
    }
    put_receipt(receipts_table, item_with_none)

    result = get_receipt(receipts_table, item_with_none["receiptId"])
    assert result is not None
    assert result["status"] == "PROCESSED"
    assert "vendor" not in result
    assert "date" not in result


def test_list_receipts_pages_through_every_receipt_newest_first(receipts_table):
    for day in [3, 1, 5, 2, 4]:
        put_receipt(
            receipts_table,
            {**SAMPLE_RECEIPT, "receiptId": f"r{day}", "createdAt": f"2026-10-0{day}T12:00:00Z"},
        )

    seen, cursor = [], None
    while True:
        page = list_receipts(receipts_table, limit=2, cursor=cursor)
        seen += [item["receiptId"] for item in page["items"]]
        cursor = page["cursor"]
        if cursor is None:
            break

    assert seen == ["r5", "r4", "r3", "r2", "r1"]


def test_query_by_vendor_matches_part_of_the_name(receipts_table):
    put_receipt(receipts_table, {**SAMPLE_RECEIPT, "vendor": "WALMART SUPERCENTER"})
    put_receipt(receipts_table, {**SAMPLE_RECEIPT, "receiptId": "2222", "vendor": "Costco"})

    result = query_by_vendor(receipts_table, "walmart")

    assert [item["vendor"] for item in result] == ["WALMART SUPERCENTER"]


def test_query_by_vendor_reads_past_the_first_page_of_the_scan(receipts_table):
    # DynamoDB stops a scan at 1 MB, so 14 receipts of 100 KB take two pages.
    for i in range(14):
        put_receipt(
            receipts_table,
            {**SAMPLE_RECEIPT, "receiptId": f"r{i:02}", "rawText": "x" * 100_000},
        )

    assert len(query_by_vendor(receipts_table, "trader joe's")) == 14
