"""Calls Textract. Separate from textract_parser.py so parsing logic can
be unit tested against saved JSON fixtures without touching AWS.
"""

import boto3

textract = boto3.client("textract")


def call_textract_analyze_expense(bucket: str, key: str) -> dict:
    """Runs Textract's analyze_expense on a file already in S3.

    Args:
        bucket: S3 bucket holding the receipt.
        key: object key of the receipt inside that bucket.

    Returns:
        Raw AnalyzeExpense response dict. Feed it into
        textract_parser.parse_expense_response.
    """
    return textract.analyze_expense(
        Document={"S3Object": {"Bucket": bucket, "Name": key}}
    )
