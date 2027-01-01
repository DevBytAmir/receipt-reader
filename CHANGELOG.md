# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`).

## [Unreleased]

### Changed

- `README.md`: a one-line summary, live tests and release badges, the Learner Lab note next to
  the deploy steps, and no links to the course's task issues.
- `CONTRIBUTING.md`: rewritten for the finished project, with the setup, the checks, how to send
  a change and how to cut a release.

## [0.2.0] - 2026-12-27

### Added

- `src/get_upload_url/handler.py`: implemented `lambda_handler` to generate S3 presigned PUT URLs for receipt uploads.
- `frontend/`: a plain HTML/CSS/JS app (no framework, no build step) with an upload form
  and a searchable receipts table. Built against mock data (`frontend/mocks/receipts.js`)
  shaped like the real API responses, so it runs and demos with no backend deployed.
  `frontend/apiClient.js` is the single swap point for wiring it to the real API once
  it's deployed.
- `src/common/textract_client.py` and `src/common/textract_parser.py`: implemented
  `call_textract_analyze_expense` and `parse_expense_response`/`extract_summary_field`.
- `src/common/dynamo.py`: implemented `put_receipt` and `get_receipt`.
- `src/ingest/handler.py`: implemented `build_receipt_item` and `lambda_handler` for the
  receipt ingestion pipeline.
- `src/common/dynamo.py`: implemented `list_receipts` and `query_by_vendor`.
- `src/get_receipt/handler.py` and `src/list_search/handler.py`: implemented
  `lambda_handler` for both, completing the API Lambdas.
- `template.yaml`: SAM template defining the S3 bucket, DynamoDB table (with the
  `vendor-date-index` GSI), API Gateway, and all four Lambdas with their triggers. Run
  `sam build && sam deploy --guided` to deploy.
- `frontend/`: a loading state while a fetch is in flight, an error message if a fetch
  fails, and a receipt detail view (click a row to see `rawText` and the rest of the
  fields).
- `scripts/smoke_test.py`: an end-to-end smoke test against a real deployed API (not
  the moto-mocked `pytest` suite) that uploads a test image through the real pipeline and
  reports exactly which step failed and why.
- `ruff.toml` with the lint and format rules, and ruff in `requirements-dev.txt`.
- A demo recording and four screenshots of the frontend on its mock data, in `media/` and at the top of the README.

### Changed

- `template.yaml`: pinned every Lambda's execution role to the AWS Academy Learner Lab's
  `LabRole` instead of per-function SAM-managed policies/roles, since Learner Lab accounts
  block `iam:CreateRole`.
- `frontend/apiClient.js` and `frontend/app.js`: failed requests now surface the real HTTP
  status and response body (e.g. "Upload failed: 403 Forbidden: ...") instead of a generic
  "try again" message, so a broken upload is diagnosable from the UI alone.
- The PROCESSED badge is slate grey instead of green.
- The Python code is formatted with ruff and passes its checks.
- The code comments are short descriptions of what each module and function does, instead of the task notes left from the scaffold.
- Messages in the app and the changelog no longer use em dashes.
- The API Lambdas build their responses with one shared helper, `src/common/http.py`, instead of each repeating the CORS headers and the Decimal conversion.
- CI runs on every push to `main` as well as on pull requests, so the README badge shows the state of `main`, and it runs `ruff check` and `ruff format --check` before the tests.

### Removed

- The unused `vendor-date-index` from the DynamoDB table. Vendor search scans the table, so nothing queried it.

### Fixed

- The frontend runs on the mock data when `frontend/config.js` is missing, as on a fresh clone, instead of showing an empty table.
- The ingest Lambda decodes the S3 key from the upload event, so files whose names have spaces or special characters are read.
- `GET /upload-url` only hands out a URL for a JPEG, PNG, PDF or TIFF file, the formats Textract reads, and answers 400 for anything else. The file picker offers the same types.
- After an upload, the frontend and `scripts/smoke_test.py` wait for that one receipt by its id. Before, they looked for it in the first page of `GET /receipts` and could miss it once the table had more receipts. The receipt id now comes from the upload key, and `GET /upload-url` returns it.
- `GET /receipts` lists receipts newest first across all pages, through a new `created-at-index`, instead of sorting each scanned page on its own. The cursor is an opaque token, `limit` must be between 1 and 100, and a bad cursor or limit answers 400. Receipts stored before this change have no `listKey` and do not appear in the list.
- `GET /search` reads every page of the table, so it no longer misses receipts once the table passes 1 MB, and it matches part of the vendor name, so "walmart" finds "WALMART SUPERCENTER". An empty `vendor` lists receipts instead.

## [0.1.0] - 2026-10-13

### Added

- Empty function stubs for all four Lambdas (`src/ingest`, `src/get_upload_url`,
  `src/get_receipt`, `src/list_search`) and the shared data layer
  (`src/common/textract_client.py`, `src/common/textract_parser.py`,
  `src/common/dynamo.py`), each with a docstring describing exactly what it needs
  to do and return.
- Full pytest suite (`tests/`) covering every stub above, using `moto` to fake S3 and
  DynamoDB and mocked Textract responses from saved fixtures. Tests fail with
  `NotImplementedError` until each stub is implemented, that's the expected starting
  state.
- Sample Textract `AnalyzeExpense` response fixtures (`tests/fixtures/`) for a normal
  receipt and one with missing/low-confidence fields.
- `README.md` with the architecture overview, stack, and API reference.
- `CONTRIBUTING.md`, `.github/pull_request_template.md`, and
  `.github/workflows/tests.yml` (pytest on every PR into `main`).
- MIT `LICENSE`.

[Unreleased]: https://github.com/DevBytAmir/receipt-reader/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/DevBytAmir/receipt-reader/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/DevBytAmir/receipt-reader/releases/tag/v0.1.0
