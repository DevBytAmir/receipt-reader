from unittest.mock import patch

from src.common.dynamo import get_receipt
from src.ingest.handler import build_receipt_item, lambda_handler
from tests.conftest import load_fixture


def s3_event(bucket: str, key: str) -> dict:
    return {
        "Records": [
            {
                "s3": {
                    "bucket": {"name": bucket},
                    "object": {"key": key},
                }
            }
        ]
    }


def test_build_receipt_item_adds_metadata():
    parsed_fields = {
        "vendor": "Trader Joe's",
        "date": "2026-09-14",
        "total": 24.57,
        "raw_text": "Trader Joe's\nTOTAL 24.57",
    }

    item = build_receipt_item("raw/receipt-1.jpg", parsed_fields)

    assert item["s3Key"] == "raw/receipt-1.jpg"
    assert item["vendor"] == "Trader Joe's"
    assert item["status"] == "PROCESSED"
    assert "receiptId" in item
    assert "createdAt" in item


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_writes_processed_receipt(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.return_value = load_fixture("sample_textract_response.json")
    event = s3_event(receipts_bucket, "raw/receipt-1.jpg")

    lambda_handler(event, context=None)

    mock_textract.assert_called_once_with(receipts_bucket, "raw/receipt-1.jpg")


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_writes_failed_status_on_textract_error(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.side_effect = Exception("Textract blew up")
    event = s3_event(receipts_bucket, "raw/receipt-2.jpg")

    lambda_handler(event, context=None)

    # the handler should not raise, and should have written a FAILED item
    # instead, pick it up with a scan since we don't know the generated id
    import boto3

    table = boto3.resource("dynamodb", region_name="us-east-1").Table(receipts_table)
    items = table.scan()["Items"]
    assert len(items) == 1
    assert items[0]["status"] == "FAILED"


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_writes_processed_receipt_with_missing_fields(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.return_value = load_fixture("sample_textract_response_missing_fields.json")
    event = s3_event(receipts_bucket, "raw/receipt-missing.jpg")

    lambda_handler(event, context=None)

    import boto3

    table = boto3.resource("dynamodb", region_name="us-east-1").Table(receipts_table)
    items = table.scan()["Items"]
    assert len(items) == 1
    assert items[0]["status"] == "PROCESSED"
    assert items[0]["vendor"] == "???"
    assert "date" not in items[0]
    assert "total" not in items[0]


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_writes_processed_receipt_with_empty_fields(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.return_value = {
        "ExpenseDocuments": [{"SummaryFields": [], "LineItemGroups": [], "Blocks": []}]
    }
    event = s3_event(receipts_bucket, "raw/receipt-empty.png")

    lambda_handler(event, context=None)

    import boto3

    table = boto3.resource("dynamodb", region_name="us-east-1").Table(receipts_table)
    items = table.scan()["Items"]
    assert len(items) == 1
    assert items[0]["status"] == "PROCESSED"
    assert "vendor" not in items[0]
    assert "date" not in items[0]
    assert "total" not in items[0]


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_decodes_the_s3_key(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.return_value = load_fixture("sample_textract_response.json")
    event = s3_event(receipts_bucket, "raw/my+receipt+%281%29.jpg")

    lambda_handler(event, context=None)

    mock_textract.assert_called_once_with(receipts_bucket, "raw/my receipt (1).jpg")


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_takes_the_receipt_id_from_the_upload_key(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.return_value = load_fixture("sample_textract_response.json")
    receipt_id = "0b0c4a52-5d3e-4a8e-9a39-1f1d3c2b8e11"

    lambda_handler(s3_event(receipts_bucket, f"raw/{receipt_id}.jpg"), context=None)

    assert get_receipt(receipts_table, receipt_id)["status"] == "PROCESSED"


@patch("src.ingest.handler.call_textract_analyze_expense")
def test_lambda_handler_failed_receipt_keeps_the_upload_id(
    mock_textract, receipts_table, receipts_bucket, monkeypatch
):
    monkeypatch.setattr("src.ingest.handler.TABLE_NAME", receipts_table)
    mock_textract.side_effect = Exception("Textract blew up")
    receipt_id = "6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"

    lambda_handler(s3_event(receipts_bucket, f"raw/{receipt_id}.png"), context=None)

    assert get_receipt(receipts_table, receipt_id)["status"] == "FAILED"
