# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`).

## [Unreleased]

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

[Unreleased]: https://github.com/DevBytAmir/receipt-reader/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/DevBytAmir/receipt-reader/releases/tag/v0.1.0
