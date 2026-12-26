"""GET /upload-url: a presigned PUT URL, so the browser uploads straight to S3."""

import json
import os
import uuid

import boto3
from botocore.client import Config

BUCKET_NAME = os.environ.get("RECEIPTS_BUCKET_NAME", "")
s3 = boto3.client("s3", config=Config(signature_version="s3v4"))


def lambda_handler(event, context):
    """Returns a presigned URL and the new key, keeping the extension of fileName if given."""
    params = event.get("queryStringParameters") or {}
    file_name = params.get("fileName") if isinstance(params, dict) else None

    ext = "bin"
    if file_name and "." in file_name:
        candidate = file_name.rsplit(".", 1)[1].strip()
        if candidate:
            ext = candidate

    key = f"raw/{uuid.uuid4()}.{ext}"
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": BUCKET_NAME, "Key": key},
        ExpiresIn=300,
    )

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
        },
        "body": json.dumps({"uploadUrl": url, "key": key}),
    }
