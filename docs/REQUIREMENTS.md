# Requirements

## Functional requirements

### FR-01 — Article input
Read UTF-8 CSV with unique id, non-empty title, valid HTTP(S) URL, and one primary keyword.

### FR-02 — Explicit run
The operator starts each run manually. Store immutable article snapshots and exact search configuration.

### FR-03 — Query definitions
Create exact-title, URL-diagnostic, and primary-keyword queries per article. URL diagnostic is an indexing clue, not a keyword rank.

### FR-04 — User-initiated Google observation
Do not use Google Search API, Search Console API, SERP API, or automated Google query submission. The operator manually types each query and manually moves between result pages in Chromium Guest. The application may observe top-level URL metadata to verify query and page offset, but must not read SERP DOM/HTML or submit queries.

### FR-05 — Guest browser and cleanup
Launch a temporary Chromium Guest session isolated from the user's personal browser profile. Automatically capture screenshot after the expected manually opened SERP is displayed. Close browser and delete temporary profile data on completion, pause, error, or interruption. Explain that remote server logs are not erased and SERPs are not guaranteed neutral.

### FR-06 — OCR and local visual AI
Use local Tesseract OCR for text evidence and local Ollama Qwen3-VL (default qwen3-vl:4b) for visual classification. No screenshot is sent to cloud services. Validate VLM output and cross-check it against OCR.

### FR-07 — Organic rank calculation
Classify visible blocks as organic, advertisement, non-organic module, or uncertain. Python calculates ordinal position from verified organic listings only. Any uncertain block before target makes position INCONCLUSIVE. Match target URL conservatively; incomplete breadcrumbs cannot prove a match. URL diagnostic must never report keyword ranking.

### FR-08 — Bounded pagination
Allow operator inspection of up to the run's configured maximum of 1–10 pages. Operator navigates pagination manually. Program verifies expected query and page offset and captures each page automatically. Store actual pages inspected.

### FR-09 — Status semantics
Use FOUND, NOT_FOUND_IN_SCOPE, BLOCKED, and INCONCLUSIVE for SERP. CAPTCHA/access denied is BLOCKED and stops. Uncertain visual/OCR/URL evidence is INCONCLUSIVE. NOT_FOUND_IN_SCOPE applies only to screenshot pages actually inspected and is not equivalent to NOT_INDEXED.

### FR-10 — Evidence and persistence
Store SQLite records for articles, runs, search observations, Page QA, and reports. Search observations include screenshot paths, OCR text, VLM analysis JSON, confidence, page count, organic count, position, matched URL, timestamps, and notes. Keep evidence local and exclude it from Git.

### FR-11 — Page QA
Use Playwright to inspect only supplied article URLs that the user owns or is explicitly authorized to test. Keep Page QA separate from SERP observation and indexing status.

### FR-12 — Reporting and resume
Generate TXT reports with configuration, query URLs, evidence paths, confidence, SERP status/rank, Page QA, coverage, and limitations. Save each completed query immediately and skip completed query pairs on resume.

## Non-functional requirements

- Python 3.12+, SQLite, Playwright/Chromium, Tesseract OCR, Ollama local.
- No cloud API keys or screenshot upload.
- Support Linux desktop and visible Chromium.
- Bounded browser/model timeouts and graceful cleanup.
- Unit tests use synthetic OCR/VLM fixtures and never query Google.
- CI runs pytest and Ruff without requiring a live Ollama server.
- Never bypass CAPTCHA, access controls, or anti-automation restrictions.
- Preserve partial results after failure.
