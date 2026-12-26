import json
import os
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

# Set before any test module gets collected, since some modules in src/
# create a boto3 client/resource at import time (the usual Lambda pattern,
# reused across warm invocations). Without a region set, that import blows
# up before moto ever gets a chance to mock anything.
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_SECURITY_TOKEN", "testing")
os.environ.setdefault("AWS_SESSION_TOKEN", "testing")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a saved Textract response JSON fixture by filename."""
    with open(FIXTURES_DIR / name) as f:
        return json.load(f)


@pytest.fixture
def aws():
    """Starts moto's mock for every AWS service used in a test."""
    with mock_aws():
        yield


@pytest.fixture
def receipts_table(aws):
    """A fake DynamoDB table with the same keys and indexes as template.yaml's ReceiptsTable."""
    table_name = "receipts-test"
    client = boto3.client("dynamodb", region_name="us-east-1")
    client.create_table(
        TableName=table_name,
        KeySchema=[{"AttributeName": "receiptId", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "receiptId", "AttributeType": "S"},
            {"AttributeName": "vendor", "AttributeType": "S"},
            {"AttributeName": "date", "AttributeType": "S"},
            {"AttributeName": "listKey", "AttributeType": "S"},
            {"AttributeName": "createdAt", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "vendor-date-index",
                "KeySchema": [
                    {"AttributeName": "vendor", "KeyType": "HASH"},
                    {"AttributeName": "date", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "created-at-index",
                "KeySchema": [
                    {"AttributeName": "listKey", "KeyType": "HASH"},
                    {"AttributeName": "createdAt", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    return table_name


@pytest.fixture
def receipts_bucket(aws):
    """A fake S3 bucket to upload/download test objects against."""
    bucket_name = "receipts-test-bucket"
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket=bucket_name)
    return bucket_name
