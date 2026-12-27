# Contributing

Small team, six people, keep this simple.

## Branching

- `main` is protected. Nobody pushes to it directly, everything goes through a PR.
- One branch per task, named by what it is, full word, not abbreviated:
  `feature/<short-description>`, `fix/<short-description>`, `docs/<short-description>`,
  `chore/<short-description>` for everything else (deps, config, cleanup).
- Merge with the **squash and merge** button (the only option this repo allows). After it's
  merged, delete your branch and pull `main` before starting the next task.

## One-time setup

```bash
git clone <repo-url>
cd receipt-reader
python -m venv .venv
.venv/Scripts/activate      # on Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

If you're on the frontend task, there's no install step, it's plain HTML/CSS/JS. Just serve
`frontend/` with anything static (ES modules don't load over `file://`):

```bash
cd frontend
python -m http.server 8000
```

## For every task

1. Pick an open issue, assign yourself (or just comment so nobody doubles up on it). There
   are more issues than people on purpose, split into small enough pieces that nobody's
   stuck on one thing for too long, grab another one once yours is merged.
2. Update `main` and branch off it:
   ```bash
   git checkout main
   git pull
   git checkout -b feature/<short-description>
   ```
3. Write the code. Run the tests for what you touched:
   ```bash
   pytest -q
   ```
   (Frontend task: there's no automated test suite for it, just open it in a browser and
   click through the upload/search flow.)
   The issue tells you exactly which test file covers your task. It's fine if other test
   files are still red, that's someone else's piece.
4. Commit and push:
   ```bash
   git add <files-you-changed>
   git commit -m "short description of what you did"
   git push -u origin feature/<short-description>
   ```
5. Open a PR into `main`. Fill in both sections of the template (What / Verified), link the
   issue with `Closes #N`.
6. Ping the group or ask for review. Merges go through DevBytAmir, that's how we keep `main`
   from turning into six people's half-finished branches at once.
7. Once merged:
   ```bash
   git checkout main
   git pull
   git branch -D feature/<short-description>
   ```
   Use `-D` not `-d`, squash merges confuse git into thinking the branch isn't merged yet.

## Before opening a PR

- [ ] `pytest -q` passes for the part you touched
- [ ] `ruff check .` and `ruff format --check .` pass
- [ ] Added a line under `[Unreleased]` in `CHANGELOG.md`
- [ ] PR description says what you did and links the issue

## CI

Every PR into `main`, and every push to it, runs `.github/workflows/tests.yml`: `ruff check .`,
`ruff format --check .` and `pytest -q`. A red X means
something broke, fix it before merging.

## Changelog

We use [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format. Add your change
under `[Unreleased]` in your PR, under `### Added` / `### Changed` / `### Fixed` as
appropriate. One line is enough, just enough for a teammate skimming it to know what moved.

Version numbers get bumped only when we cut a release (tag `main`), not on every PR.

## Cutting a release

1. Rename `[Unreleased]` in `CHANGELOG.md` to the new version and date (e.g.
   `## [0.2.0] - 2026-11-01`), and add a fresh empty `[Unreleased]` above it.
2. Add the compare link at the bottom of `CHANGELOG.md`, that's what makes the version
   heading clickable on GitHub:
   ```
   [Unreleased]: https://github.com/DevBytAmir/receipt-reader/compare/v0.2.0...HEAD
   [0.2.0]: https://github.com/DevBytAmir/receipt-reader/compare/v0.1.0...v0.2.0
   ```
3. Update the version badge at the top of `README.md`.
4. Commit, then tag and push the tag (annotated, not lightweight):
   ```bash
   git tag -a v0.2.0 -m "Release v0.2.0"
   git push origin v0.2.0
   ```
5. Turn the tag into a GitHub release from the repo's **Releases** tab.
