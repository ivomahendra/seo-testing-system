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

**Constraint:** Automated Google Search collection may be restricted. The search component must support a compliant human-assisted/manual capture fallback and stop on CAPTCHA or blocking. No API does not imply permission to scrape.

## TD-004 — Indonesia search locale

**Decision:** Configure searches for Indonesia and Indonesian language (gl=id, hl=id, and an appropriate Google domain).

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

**Decision:** The operator starts a run manually; no scheduler in the MVP.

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
