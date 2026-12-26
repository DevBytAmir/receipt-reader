"""GET /upload-url: a presigned PUT URL, so the browser uploads straight to S3."""

import os
import uuid

import boto3
from botocore.client import Config

from src.common.http import json_response

BUCKET_NAME = os.environ.get("RECEIPTS_BUCKET_NAME", "")
s3 = boto3.client("s3", config=Config(signature_version="s3v4"))

# The formats Textract AnalyzeExpense accepts.
SUPPORTED_EXTENSIONS = {"jpg", "jpeg", "png", "pdf", "tif", "tiff"}


def lambda_handler(event, context):
    """Returns a presigned URL, its key and receipt id, or 400 for a file Textract can't read."""
    params = event.get("queryStringParameters") or {}
    file_name = params.get("fileName") or ""

    ext = file_name.rsplit(".", 1)[1].strip().lower() if "." in file_name else ""
    if ext not in SUPPORTED_EXTENSIONS:
        return json_response(400, {"error": "upload a JPEG, PNG, PDF or TIFF file"})

    receipt_id = str(uuid.uuid4())
    key = f"raw/{receipt_id}.{ext}"
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": BUCKET_NAME, "Key": key},
        ExpiresIn=300,
    )

    return json_response(200, {"uploadUrl": url, "key": key, "receiptId": receipt_id})
