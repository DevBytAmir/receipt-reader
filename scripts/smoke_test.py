#!/usr/bin/env python3
"""End-to-end smoke test against a real deployed receipt-reader API.

Unlike tests/, which run entirely against moto (a fake in-memory AWS) and
never touch a real account, this script hits your actual deployed API
Gateway URL and walks the real pipeline: get a presigned upload URL, PUT
a tiny test image straight to S3 (same as the frontend does), then poll
GET /receipts until the ingest Lambda has processed it, printing exactly
what happened at each step. If something is broken, you see which step
failed and why (including the ingest Lambda's own error message), instead
of digging through CloudWatch logs or guessing from a generic frontend
"upload failed" message.

Usage:
    Set API_BASE_URL below to the same value you'd put in
    frontend/apiClient.js, then run:

    python scripts/smoke_test.py

Only uses the standard library, no extra dependencies to install.
"""

import json
import sys
import time
import urllib.error
import urllib.request

# Same value you'd put in frontend/apiClient.js's API_BASE_URL, no trailing
# slash (e.g. "https://abc123.execute-api.us-east-1.amazonaws.com/dev").
API_BASE_URL = "REPLACE_WITH_API_GATEWAY_URL"

# Smallest possible valid PNG (1x1 grayscale pixel), so Textract has a
# real image to attempt AnalyzeExpense on. It's not a receipt, so expect
# the ingest Lambda to write a PROCESSED item with empty/None fields, or
# FAILED if Textract outright rejects it, not a vendor/total match, that's
# expected and still proves the S3 -> Lambda -> DynamoDB wiring works.
TINY_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108000000003a7e"
    "9b550000000a49444154789c63f80f0001010100b138f6140000000049454e"
    "44ae426082"
)

POLL_INTERVAL_SECONDS = 2
POLL_TIMEOUT_SECONDS = 60


def request(method: str, url: str, body: bytes | None = None, headers: dict | None = None):
    req_headers = dict(headers or {})
    # Avoid urllib's default 'application/x-www-form-urlencoded' when body is bytes
    if body is not None and "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "image/png"
    req = urllib.request.Request(url, data=body, method=method, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def step(label: str):
    print(f"\n--- {label} ---")


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    sys.exit(1)


def main():
    if API_BASE_URL == "REPLACE_WITH_API_GATEWAY_URL":
        fail("Set API_BASE_URL at the top of this script to your real API Gateway URL.")
    api_base_url = API_BASE_URL.rstrip("/")

    step("1/4 Requesting a presigned upload URL (GET /upload-url)")
    status, body = request("GET", f"{api_base_url}/upload-url?fileName=smoke-test.png")
    if status != 200:
        fail(f"GET /upload-url returned {status}: {body!r}")
    try:
        payload = json.loads(body)
        upload_url, key = payload["uploadUrl"], payload["key"]
    except (json.JSONDecodeError, KeyError) as e:
        fail(f"GET /upload-url returned 200 but an unexpected body: {body!r} ({e})")
    print(f"PASS: got key={key}")

    step("2/4 Uploading a test image straight to S3 (PUT presigned URL)")
    status, body = request("PUT", upload_url, body=TINY_PNG)
    if status not in (200, 204):
        fail(f"PUT to the presigned URL returned {status}: {body!r}")
    print("PASS: upload accepted by S3")

    step("3/4 Waiting for the ingest Lambda to process it (polling GET /receipts)")
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    found = None
    while time.time() < deadline:
        status, body = request("GET", f"{api_base_url}/receipts?limit=50")
        if status != 200:
            fail(f"GET /receipts returned {status}: {body!r}")
        items = json.loads(body).get("items", [])
        found = next((item for item in items if item.get("s3Key") == key), None)
        if found and found.get("status") in ("PROCESSED", "FAILED"):
            break
        print(f"  ...not processed yet (checked {len(items)} items), retrying")
        time.sleep(POLL_INTERVAL_SECONDS)

    if found is None:
        fail(
            "Never saw an item with this s3Key show up in GET /receipts within "
            f"{POLL_TIMEOUT_SECONDS}s. Either the S3 ObjectCreated trigger isn't firing, "
            "or the ingest Lambda is erroring before it writes anything (check its "
            "CloudWatch logs: `sam logs -n IngestFunction --tail`)."
        )

    if found["status"] == "FAILED":
        fail(
            f"ingest Lambda wrote a FAILED record: {found.get('error', '(no error field)')}\n"
            "This confirms S3 -> Lambda -> DynamoDB wiring works, Textract or parsing "
            "itself is what's erroring (check the error message above)."
        )
    print(f"PASS: receiptId={found['receiptId']} status={found['status']}")

    step("4/4 Fetching that single receipt (GET /receipts/{id})")
    status, body = request("GET", f"{api_base_url}/receipts/{found['receiptId']}")
    if status != 200:
        fail(f"GET /receipts/{{id}} returned {status}: {body!r}")
    print(f"PASS: {body.decode()}")

    print("\nAll steps passed. The backend pipeline is working end to end.")


if __name__ == "__main__":
    main()
