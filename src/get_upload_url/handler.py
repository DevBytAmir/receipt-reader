"""API Gateway handler for GET /upload-url.

Hands back a presigned S3 PUT URL so the browser uploads the receipt
file straight to S3, instead of routing the bytes through API Gateway
and this Lambda.
"""

import json
import os
import uuid

import boto3
from botocore.client import Config

BUCKET_NAME = os.environ.get("RECEIPTS_BUCKET_NAME", "")
s3 = boto3.client("s3", config=Config(signature_version="s3v4"))


def lambda_handler(event, context):
    """Returns a presigned URL for a new receipt upload.

    Generate a new unique S3 key (e.g. "raw/<uuid>.jpg", keep the
    extension from the "fileName" query param if one was given), then
    presign a PUT URL for it with s3.generate_presigned_url.

    Returns:
        API Gateway proxy response: {"statusCode": 200, "body": "<json>"}
        where the JSON body is {"uploadUrl": "...", "key": "..."}.
    """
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

