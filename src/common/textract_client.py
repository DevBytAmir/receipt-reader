"""The one Textract call, kept apart from the parser so parsing can be tested on saved responses."""

import boto3

textract = boto3.client("textract")


def call_textract_analyze_expense(bucket: str, key: str) -> dict:
    """Runs AnalyzeExpense on a receipt that is already in S3."""
    return textract.analyze_expense(Document={"S3Object": {"Bucket": bucket, "Name": key}})
