# Technical Decisions

## TD-001 — Python, SQLite, and local CLI
Use Python and SQLite for a lightweight Linux application without a required cloud service.

## TD-002 — Playwright and Chromium
Use Playwright with Chromium for isolated browser lifecycles. Page QA contexts are ephemeral and limited to owned/authorized URLs.

## TD-003 — No Google APIs and no automated queries
Do not use Search APIs or automated Google query submission. The user manually initiates each search and pagination action. The application observes top-level URL metadata only to verify query and page offset.

## TD-004 — Chromium Guest with disposable profile
Launch a visible Chromium Guest session using a temporary user-data directory. Delete that directory on cleanup. This removes local temporary browser state, not remote logs, and does not guarantee unbiased results.

## TD-005 — Screenshot-only SERP interpretation
Do not read Google SERP DOM or HTML. Capture screenshots after the manually initiated SERP is visible. Screenshot pixels are the sole source for SERP visual interpretation.

## TD-006 — Tesseract OCR and Qwen3-VL 4B
Use local Tesseract (Indonesian and English) for text extraction and local Ollama qwen3-vl:4b for visual classification. No embedding model or cloud vision API is required.

## TD-007 — Deterministic ranking and conservative URL matching
The VLM must not provide authoritative rank values. Python counts only confidently classified organic results and validates title/URL against OCR evidence. Any uncertain result before target makes position INCONCLUSIVE. URL diagnostic is an indexing clue, not a ranking metric.

## TD-008 — Manual pagination, bounded to ten pages
The operator manually moves to the next result page. The application verifies the expected start offset and captures the screenshot. Store actual pages inspected; maximum is configurable from one to ten.

## TD-009 — Evidence retention
Persist screenshot paths, OCR text, VLM analysis JSON, confidence, and timestamps. Keep screenshot files under data/evidence/, excluded from Git. The user controls local evidence retention.

## TD-010 — Explicit blocked state
CAPTCHA, unusual traffic, and access denied are BLOCKED. Stop the observation; no retry, CAPTCHA solving, stealth, proxy rotation, or bypass.

## TD-011 — Separate SERP and Page QA
SERP observations measure visible search-result appearance. Page QA checks supplied owned/authorized article URLs. Neither result proves the other.

## TD-012 — No artificial engagement
Never simulate dwell time, visits, or scrolling to influence rankings or metrics.
