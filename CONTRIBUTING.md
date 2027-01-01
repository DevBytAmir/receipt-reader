# Contributing

Receipt Reader started as a six-person group project for an AWS course. It is finished, but
fixes and improvements are welcome.

## Setup

```bash
git clone https://github.com/DevBytAmir/receipt-reader.git
cd receipt-reader
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

The frontend is plain HTML/CSS/JS with no install step. ES modules don't load over
`file://`, so serve it instead of opening the HTML file directly:

```bash
cd frontend
python -m http.server 8000
```

## Checks

CI (`.github/workflows/tests.yml`) runs these on every pull request and every push to `main`.
Run them before you open a pull request:

```bash
ruff check .
ruff format --check .
pytest -q
```

The frontend has no automated tests. Open it in a browser and click through upload, search
and the receipt detail view.

## Sending a change

1. Branch off `main`: `feature/<short-description>`, `fix/<short-description>`,
   `docs/<short-description>` or `chore/<short-description>`.
2. Write commits as one-line [Conventional Commits](https://www.conventionalcommits.org/) with
   a scope, for example `fix(api): list receipts newest first across pages`.
3. Add a line under `[Unreleased]` in `CHANGELOG.md`, under `### Added`, `### Changed` or
   `### Fixed`. The format is [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
4. Open a pull request into `main` and fill in the template. `main` is protected and only
   takes squash merges.

## Cutting a release

1. Rename `[Unreleased]` in `CHANGELOG.md` to the new version and date (for example
   `## [0.3.0] - 2027-01-15`), and add a fresh empty `[Unreleased]` above it.
2. Add the compare link at the bottom of `CHANGELOG.md`:
   ```
   [Unreleased]: https://github.com/DevBytAmir/receipt-reader/compare/v0.3.0...HEAD
   [0.3.0]: https://github.com/DevBytAmir/receipt-reader/compare/v0.2.0...v0.3.0
   ```
3. Commit it as `chore(release): v0.3.0`, then tag and push the tag:
   ```bash
   git tag -s v0.3.0 -m "v0.3.0"
   git push origin v0.3.0
   ```
4. Create the GitHub release from the tag, titled `Receipt Reader v0.3.0`, with that
   version's `CHANGELOG.md` section as its notes.
