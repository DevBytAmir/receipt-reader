<div align="center">

# Receipt Reader

**A serverless AWS pipeline that reads a receipt image and stores the vendor, date and total.**

[![Tests](https://img.shields.io/github/actions/workflow/status/DevBytAmir/receipt-reader/tests.yml?branch=main&style=flat-square&label=tests)](https://github.com/DevBytAmir/receipt-reader/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/DevBytAmir/receipt-reader?style=flat-square&color=2b2b2b)](https://github.com/DevBytAmir/receipt-reader/releases/latest)
[![Python 3.13](https://img.shields.io/badge/python-3.13-2b2b2b?style=flat-square)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-2b2b2b?style=flat-square)](./LICENSE)

Upload a receipt image to S3, Textract extracts the vendor, date, and total, a Lambda
function stores the result in DynamoDB, and a small API makes every receipt
searchable by vendor.

Built as a group project for an AWS course, six people.

<img src="media/demo.webp" alt="Viewing a receipt, searching by vendor, and uploading a new receipt that goes from PROCESSING to PROCESSED, on the frontend's mock data" width="900">

</div>

| Receipts | Receipt detail |
| --- | --- |
| ![The receipts table with two processed receipts and one failed one](media/screens/list.webp) | ![The detail view of a Costco receipt with its extracted text](media/screens/detail.webp) |
| **Upload** | **Search** |
| ![A new upload at the top of the table, still processing](media/screens/processing.webp) | ![The table filtered to Trader Joe's after searching for "trader"](media/screens/search.webp) |

The recording and screenshots run on the frontend's mock data, so no AWS account is needed to
try it.

## How it works

```
1. Client  --GET /upload-url-->  API Gateway --> GetUploadUrlFunction
   Client  <--presigned S3 URL---------------------------|

2. Client  --PUT receipt file-->  S3 (raw receipts bucket)
                                         |
                                         | ObjectCreated event
                                         v
                                  IngestFunction --AnalyzeExpense--> Textract
                                         |
                                         v
                              DynamoDB (Receipts table)
                                         ^
3. Client  --GET /receipts, /receipts/{id}, /search-->  API Gateway
                                         |
                         GetReceiptFunction / ListSearchFunction
   Client  <--JSON response----------------------------------|
```

- **Upload**: the client asks for a presigned S3 URL (`GET /upload-url`) and uploads the
  file straight to S3, so the receipt image never passes through API Gateway or Lambda.
- **Ingest**: an S3 event triggers a Lambda function, which calls Textract's
  `AnalyzeExpense`, pulls out the vendor, date, and total, and writes a record to
  DynamoDB. A failed extraction still gets recorded, with a `FAILED` status, instead of
  silently disappearing.
- **Read / search**: three more Lambdas sit behind API Gateway, fetching a single
  receipt by id, listing receipts newest first through a DynamoDB index on `createdAt`,
  or searching them by vendor name.

## Stack

- **Amazon S3** for the raw receipt uploads
- **Amazon Textract** (`AnalyzeExpense`) for OCR and field extraction
- **AWS Lambda** (Python 3.13) for the ingest pipeline and the API
- **Amazon DynamoDB** for storing extracted receipt data
- **Amazon API Gateway** for the REST API
- **AWS SAM** for infrastructure as code
- Plain **HTML/CSS/JS** for the frontend, no framework, no build step

## Project structure

```
template.yaml            SAM template: S3, DynamoDB, Lambdas, API Gateway
src/
  common/                shared helpers used by more than one Lambda
    textract_client.py   calls Textract
    textract_parser.py   turns a Textract response into {vendor, date, total, raw_text}
    dynamo.py            reads/writes the Receipts table
    http.py              JSON responses with the CORS headers
  ingest/                S3-triggered Lambda: Textract -> parse -> DynamoDB
  get_upload_url/        API Lambda: GET /upload-url
  get_receipt/           API Lambda: GET /receipts/{id}
  list_search/           API Lambda: GET /receipts, GET /search
tests/
  fixtures/              sample Textract responses used by the tests
  conftest.py            shared pytest fixtures (fake S3/DynamoDB via moto)
frontend/                plain HTML/CSS/JS, built against mock data
  apiClient.js           the one place the app calls the API, or the mock data
  config.example.js      copy to config.js to point the app at a deployed stack
  mocks/receipts.js      sample receipts shaped like the real API response
scripts/smoke_test.py    end-to-end check against a deployed stack
media/                   the demo recording and screenshots in this README
```

## Getting started

```bash
git clone https://github.com/DevBytAmir/receipt-reader.git
cd receipt-reader
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
ruff check . && ruff format --check .
```

Deploying to AWS requires the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html):

```bash
sam build
sam deploy --guided
```

> **Built for an AWS Academy Learner Lab.** `template.yaml` pins every Lambda's execution
> role to `LabRole` (via the `AWS::AccountId` pseudo parameter), because a Learner Lab
> account blocks `iam:CreateRole` and so can't use SAM's default per-function roles.
> Outside a Learner Lab, drop that `Role:` line from each function and add per-function
> `Policies` (`S3ReadPolicy`, `DynamoDBWritePolicy`, etc.) instead, for least privilege.

Once deployed, verify the real pipeline end to end (not the mocked `pytest` suite): set
`API_BASE_URL` at the top of `scripts/smoke_test.py` to your real API Gateway URL, then run:

```bash
python scripts/smoke_test.py
```

It uploads a tiny test image through the real `/upload-url` and S3, waits for the ingest
Lambda to process it, and prints exactly which step failed (and the ingest Lambda's own
error message, if any) instead of a generic failure.

The frontend runs against mock data out of the box, no backend needed. ES modules don't
load over `file://`, so serve it instead of opening the HTML file directly:

```bash
cd frontend
python -m http.server 8000
```

Then visit `http://localhost:8000`. To point it at a deployed stack, copy
`frontend/config.example.js` to `frontend/config.js` (Git ignores it), set `USE_MOCK` to
`false` and `API_BASE_URL` to the stack's `ApiUrl` output.

## API

| Method | Path                    | Description                                                  |
|--------|-------------------------|--------------------------------------------------------------|
| GET    | `/upload-url?fileName=` | A presigned S3 URL for a JPEG, PNG, PDF or TIFF upload       |
| GET    | `/receipts`             | Lists receipts, paginated                                    |
| GET    | `/receipts/{id}`        | One receipt by id                                            |
| GET    | `/search?vendor=`       | Receipts whose vendor contains the search, in any casing     |

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for how to run the checks and send a change.

## License

[MIT](./LICENSE)
