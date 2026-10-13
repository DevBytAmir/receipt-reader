"""API Gateway handler for GET /upload-url.

Hands back a presigned S3 PUT URL so the browser uploads the receipt
file straight to S3, instead of routing the bytes through API Gateway
and this Lambda.
"""

import os
import uuid

import boto3

BUCKET_NAME = os.environ.get("RECEIPTS_BUCKET_NAME", "")
s3 = boto3.client("s3")


def lambda_handler(event, context):
    """Returns a presigned URL for a new receipt upload.

    Generate a new unique S3 key (e.g. "raw/<uuid>.jpg", keep the
    extension from the "fileName" query param if one was given), then
    presign a PUT URL for it with s3.generate_presigned_url.

    Returns:
        API Gateway proxy response: {"statusCode": 200, "body": "<json>"}
        where the JSON body is {"uploadUrl": "...", "key": "..."}.
    """
    raise NotImplementedError
