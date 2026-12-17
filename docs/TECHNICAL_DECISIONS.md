# Technical Decisions

Decisions agreed for the MVP. Revisit only with evidence or an explicit scope change.

## TD-001 — Python

**Decision:** Use Python.

**Reason:** Mature Linux ecosystem, browser automation support, and straightforward CSV, SQLite, and reporting libraries.

## TD-002 — Playwright and Chromium

**Decision:** Use Playwright with Chromium for page QA.

**Reason:** Reliable browser lifecycle and isolated contexts. Selenium remains a possible alternative, not the initial choice.

**Clarification:** A fresh Playwright context is isolated, not guaranteed neutral or unpersonalized.

## TD-003 — No Google API in the MVP

**Decision:** Do not require Google Search API or Search Console API for the first release.

**Reason:** The user wants a local browser-based workflow without API credentials.

**Constraint:** The MVP uses human-assisted SERP inspection. It does not scrape Google result pages. CAPTCHA or access-denied responses are recorded as BLOCKED and the observation stops. No API does not imply permission to scrape.

## TD-004 — Indonesia search locale

**Decision:** Configure searches for Indonesia and Indonesian language (google.co.id, hl=id, gl=id).

**Reason:** Target audience and desired observations are Indonesia-oriented.

**Constraint:** Locale parameters do not fully control location, personalization, or data-center variation. Record configuration and timestamp.

## TD-005 — Ten-page maximum

**Decision:** Maximum search scope is ten result pages per query.

**Reason:** Bounded observation window.

**Constraint:** Record actual pages/results inspected. If fewer are available, report actual scope.

## TD-006 — One keyword per article

**Decision:** Each article row contains exactly one primary keyword.

**Reason:** Keeps input and reporting unambiguous. Secondary keywords are outside the MVP.

## TD-007 — Manual, one-off execution

**Decision:** The operator starts each run manually; no scheduler in the MVP. SERP inspection is human-assisted through the default browser.

## TD-008 — CSV input, SQLite history, TXT reports

**Decision:** Use CSV for input, SQLite for local history, and plain-text reports.

**Reason:** Lightweight, portable, and easy to inspect.

## TD-009 — Separate search visibility and page QA

**Decision:** Treat SERP observations and direct page checks as separate test categories.

**Reason:** A page loading successfully does not prove indexing; a SERP observation does not prove technical health.

## TD-010 — No artificial engagement

**Decision:** Do not simulate long dwell time, visits, or scrolling to influence rankings, traffic, or advertising metrics.

**Reason:** Such activity does not establish indexing status and contaminates measurement. Optional scrolling is limited to functional rendering checks on owned/authorized pages.

## TD-011 — Defer local AI

**Decision:** No local model in the MVP.

**Reason:** CSV validation, URL matching, result classification, and report generation are deterministic tasks. Reconsider AI only for a concrete analysis need.

## TD-012 — Human-assisted SERP capture

**Decision:** Build query URLs and open them in the user's default browser; the operator manually classifies and records organic results.

**Reason:** Supports the no-API requirement without assuming automated Google scraping is permitted.

**Constraint:** Persist each completed query immediately and skip saved article/query pairs when resuming. Stop on CAPTCHA or access denied. Never bypass access controls.

## TD-013 — Conservative target URL matching

**Decision:** Normalize scheme/host case and non-root trailing slash only.

**Reason:** Avoid falsely treating different paths, query strings, or domains as the same result. A different candidate URL is INCONCLUSIVE until redirect/canonical evidence is handled separately.


## TD-014 — Ephemeral Playwright context per article

**Decision:** Use Playwright with Chromium for direct QA of owned or explicitly authorized article URLs. Create a fresh non-persistent browser context for each article and close it immediately after inspection.

**Reason:** Prevent cookies and browser storage from leaking between article checks without using the user's personal browser profile.

**Constraint:** This only clears local context state. It does not delete server-side access logs, Google-side records, or other remote telemetry. Do not automate Google SERP collection through this page-QA workflow.

## TD-015 — Deterministic content analysis; no artificial dwell time

**Decision:** Extract the article's main text in memory and calculate structural/content signals, including word count and estimated reading time at 200 words per minute. Persist metrics and findings, not the full article body.

**Reason:** Provide reproducible article diagnostics without adding a local AI dependency or retaining unnecessary page content.

**Constraint:** Estimated reading time is not a 10–15 minute browser wait. Do not simulate human visits, scrolling, or dwell time to influence search rankings or traffic metrics.
