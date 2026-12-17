# Development Roadmap

## Phase 0 — Documentation baseline

- [x] Confirm project purpose and ownership scope.
- [x] Confirm one primary keyword per article.
- [x] Confirm manual execution.
- [x] Define Indonesia-oriented search configuration.
- [x] Define maximum ten-page observation scope.
- [x] Define statuses and measurement caveats.
- [x] Document initial architecture and decisions.

## Phase 1 — Project foundation

- [x] Add Python package and CLI entry point.
- [x] Add dependency and development configuration.
- [x] Add CSV example and strict input validation.
- [x] Add typed domain models and status enums.
- [x] Add basic logging and configuration defaults.
- [x] Add unit-test and lint setup.
- [x] Add SQLite bootstrap schema for the initial data entities.

## Phase 2 — Storage and reporting

- [x] Design and implement SQLite schema, including additive migration from the Phase 1 database.
- [x] Persist article snapshots, runs, search observations, and page checks.
- [x] Generate per-run TXT reports with local-time display and explicit limitations.
- [x] Add persistence and report tests.

## Phase 3 — Search observation workflow

- [x] Define query construction for title, URL diagnostic, and keyword.
- [x] Implement Indonesia-oriented Google Search URL construction.
- [x] Implement human-assisted SERP capture through the default browser.
- [x] Persist each completed observation immediately.
- [x] Resume interrupted runs by skipping already recorded article/query pairs.
- [x] Apply conservative URL matching; differing candidates remain inconclusive.
- [x] Track pages and organic listings actually inspected, with a maximum of ten pages.
- [x] Test query generation, locale, URL matching, persistence, resume, delay, safe pause, invalid URL handling, and invalid run state.
- [ ] Validate the workflow manually on a small sample of portfolio articles.

## Phase 4 — Article page QA

- [ ] Add Playwright Chromium lifecycle.
- [ ] Use isolated browser contexts.
- [ ] Check navigation, HTTP response, title, canonical URL, and main content.
- [ ] Add basic rendering and image checks.
- [ ] Add controlled fixture-based browser tests.

## Phase 5 — Integration and quality

- [ ] Integrate manual run workflow.
- [ ] Preserve partial results after failures.
- [ ] Verify report correctness end to end.
- [ ] Document Fedora setup and usage.
- [ ] Review privacy, data retention, and operational safeguards.

## Phase 6 — Possible future enhancements

- [ ] Optional Search Console URL Inspection integration for verified properties.
- [ ] Historical position comparison and trend summaries.
- [ ] HTML or CSV report export.
- [ ] Optional local AI for qualitative content diagnostics.
- [ ] Optional multi-locale runs as separate observations.

## Release gate

Do not call the MVP complete until input validation, persistence, status semantics, reporting, browser QA, and the compliant search-observation path have automated tests and documented limitations.
