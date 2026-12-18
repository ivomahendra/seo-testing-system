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
- [x] Persist exact search configuration, generated query URLs, timestamps, and non-identifying runtime metadata.
- [x] Test query generation, locale, URL matching, persistence, migrations, resume, and invalid run state.
- [ ] Validate the workflow manually on a small sample of portfolio articles.

## Phase 4 — Article page QA

- [x] Add optional Playwright Chromium lifecycle and a `page-qa` CLI command.
- [x] Use a fresh non-persistent browser context for each article.
- [x] Check navigation, HTTP response, final URL, title, canonical URL, and main content.
- [x] Analyze meta description, H1/heading outline, word count, estimated reading time, keyword occurrences, internal/external links, image alt text, and broken-image signals.
- [x] Capture observable document readiness, uncaught page runtime errors, browser console errors, and desktop viewport dimensions (not visual-regression testing).
- [x] Persist structured metrics and findings through SQLite and include them in TXT reports.
- [x] Add controlled local-fixture browser integration coverage in CI.
- [x] Run local Chromium smoke test against all 18 owned Indonesian portfolio articles (18 PASS, 0 failed/incomplete).

## Phase 5 — Integration and quality

- [x] Integrate manual run workflow.
- [x] Preserve partial results after failures and resume without discarding saved observations.
- [x] Generate interim and final TXT reports with status and coverage summaries.
- [x] Document Linux/Fedora setup and usage.
- [x] Document privacy, data retention, and operational safeguards.
- [ ] Final release verification after implementation is complete.

## Phase 6 — Possible future enhancements

- [ ] Optional Search Console URL Inspection integration for verified properties.
- [ ] Historical position comparison and trend summaries.
- [ ] HTML or CSV report export.
- [ ] Optional local AI for qualitative content diagnostics.
- [ ] Optional multi-locale runs as separate observations.

## Release gate

Do not call the MVP complete until input validation, persistence, status semantics, reporting, browser QA, and the compliant search-observation path have automated tests and documented limitations. Final release verification is a separate step after implementation; it must not be confused with simulated traffic or repeated live SERP experiments.
