# Development Roadmap

## Phase 0 — Documentation baseline
- [x] Confirm project purpose, input, statuses, and Indonesia-oriented configuration.
- [x] Define compliance boundary: no APIs, automated query submission, SERP DOM scraping, or bypass.

## Phase 1 — Project foundation
- [x] Python package, CLI, CSV validation, domain models, logging, lint, and tests.
- [x] SQLite schema and additive migrations.

## Phase 2 — Storage and reporting
- [x] Persist article snapshots, runs, observations, Page QA, and report paths.
- [x] Generate TXT reports and test persistence.

## Phase 3 — SERP visual observation
- [x] Define exact-title, URL-diagnostic, and primary-keyword query text.
- [x] Add disposable Chromium Guest lifecycle.
- [x] Require user-initiated query and manual pagination.
- [x] Capture screenshot after expected SERP navigation.
- [x] Add local Tesseract OCR and Ollama Qwen3-VL adapter.
- [x] Validate VLM output and OCR evidence; calculate organic rank deterministically.
- [x] Record screenshot, OCR, confidence, VLM analysis, page count, and status.
- [x] Preserve resume behavior and stop on CAPTCHA/access denied.
- [x] Complete CI and static verification after implementation.
- [x] Preserve exact-title search operators during manual SERP verification.

## Phase 4 — Article Page QA
- [x] Playwright Chromium lifecycle for owned/authorized pages.
- [x] Structured technical/content checks and SQLite persistence.
- [x] Local fixture browser integration coverage.

## Phase 5 — Integration and release
- [x] Integrate SERP capture, Page QA, resumable workflow, and TXT report.
- [x] Update CLI and setup documentation for Arch Linux.
- [x] Finish static review and CI checks.
- [x] Prepare pull request for user review.
- [x] Merge reviewed implementation changes into the development branch.
- [ ] Pull latest development branch to the local laptop after implementation is complete.
- [ ] Live manual acceptance test after implementation is complete.

## Release gate
Do not declare completion until CI, migration tests, visual-analysis fixture tests, CLI checks, documentation review, and pull-request review are complete. Live Google SERP acceptance testing is a separate final step and remains user-initiated.
