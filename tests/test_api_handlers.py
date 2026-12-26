import json
from decimal import Decimal

from src.common.dynamo import put_receipt
from src.get_receipt.handler import lambda_handler as get_receipt_handler
from src.get_upload_url.handler import lambda_handler as get_upload_url_handler
from src.list_search.handler import lambda_handler as list_search_handler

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


def test_get_receipt_found(receipts_table, monkeypatch):
    monkeypatch.setattr("src.get_receipt.handler.TABLE_NAME", receipts_table)
    put_receipt(receipts_table, SAMPLE_RECEIPT)
    event = {"pathParameters": {"id": SAMPLE_RECEIPT["receiptId"]}}

    response = get_receipt_handler(event, context=None)

    assert response["statusCode"] == 200
    assert response["headers"]["Access-Control-Allow-Origin"] == "*"
    body = json.loads(response["body"])
    assert body["vendor"] == "Trader Joe's"
    assert body["total"] == 24.57


def test_get_receipt_not_found(receipts_table, monkeypatch):
    monkeypatch.setattr("src.get_receipt.handler.TABLE_NAME", receipts_table)
    event = {"pathParameters": {"id": "does-not-exist"}}

    response = get_receipt_handler(event, context=None)

    assert response["statusCode"] == 404
    assert response["headers"]["Access-Control-Allow-Origin"] == "*"


def test_list_search_lists_all_when_no_vendor_param(receipts_table, monkeypatch):
    monkeypatch.setattr("src.list_search.handler.TABLE_NAME", receipts_table)
    put_receipt(receipts_table, SAMPLE_RECEIPT)
    event = {"queryStringParameters": None}

    response = list_search_handler(event, context=None)

    assert response["statusCode"] == 200
    assert response["headers"]["Access-Control-Allow-Origin"] == "*"
    body = json.loads(response["body"])
    assert len(body["items"]) == 1


def test_list_search_filters_by_vendor(receipts_table, monkeypatch):
    monkeypatch.setattr("src.list_search.handler.TABLE_NAME", receipts_table)
    put_receipt(receipts_table, SAMPLE_RECEIPT)
    other_receipt = {**SAMPLE_RECEIPT, "receiptId": "2222", "vendor": "Costco"}
    put_receipt(receipts_table, other_receipt)
    event = {"queryStringParameters": {"vendor": "Trader Joe's"}}

    response = list_search_handler(event, context=None)

    assert response["statusCode"] == 200
    assert response["headers"]["Access-Control-Allow-Origin"] == "*"
    body = json.loads(response["body"])
    assert len(body["items"]) == 1
    assert body["items"][0]["vendor"] == "Trader Joe's"


def test_get_upload_url_returns_presigned_url(receipts_bucket, monkeypatch):
    monkeypatch.setattr("src.get_upload_url.handler.BUCKET_NAME", receipts_bucket)
    event = {"queryStringParameters": {"fileName": "receipt.jpg"}}

    response = get_upload_url_handler(event, context=None)

    assert response["statusCode"] == 200
    assert response["headers"]["Access-Control-Allow-Origin"] == "*"
    body = json.loads(response["body"])
    assert "uploadUrl" in body
    assert body["key"] == f"raw/{body['receiptId']}.jpg"


def test_get_upload_url_keeps_a_supported_extension_in_lowercase(receipts_bucket, monkeypatch):
    monkeypatch.setattr("src.get_upload_url.handler.BUCKET_NAME", receipts_bucket)
    event = {"queryStringParameters": {"fileName": "Scan 01.PDF"}}

    response = get_upload_url_handler(event, context=None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["key"].endswith(".pdf")


def test_get_upload_url_rejects_an_unsupported_file_type(receipts_bucket, monkeypatch):
    monkeypatch.setattr("src.get_upload_url.handler.BUCKET_NAME", receipts_bucket)

    for file_name in ["notes.txt", "receipt", "receipt.jpg/../../x.exe", None]:
        params = {"fileName": file_name} if file_name else None
        response = get_upload_url_handler({"queryStringParameters": params}, context=None)

        assert response["statusCode"] == 400, file_name
        assert "error" in json.loads(response["body"])


def test_list_search_rejects_a_bad_limit_or_cursor(receipts_table, monkeypatch):
    monkeypatch.setattr("src.list_search.handler.TABLE_NAME", receipts_table)

    for params in [{"limit": "0"}, {"limit": "101"}, {"limit": "ten"}, {"cursor": "not-a-cursor"}]:
        response = list_search_handler({"queryStringParameters": params}, context=None)

        assert response["statusCode"] == 400, params
