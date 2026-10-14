import boto3
textract = boto3.client("textract")

def call_textract_analyze_expense(bucket: str, key: str) -> dict:
    # ask AWS to read the receipt
    return textract.analyze_expense(
        Document={
            "S3Object": {
                "Bucket": bucket, 
                "Name": key}
            })