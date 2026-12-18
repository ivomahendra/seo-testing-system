# Requirements

## Functional requirements

### FR-01 — Article input

Read a UTF-8 CSV containing:
- id: stable unique article identifier.
- title: published article title.
- url: canonical or preferred target URL (HTTP or HTTPS).
- keyword: exactly one primary keyword.

Reject missing values, duplicate IDs, malformed URLs, unsupported URL schemes, and empty titles or keywords.

### FR-02 — Manual execution

The operator explicitly starts each run. The MVP does not schedule recurring jobs or run unattended.

### FR-03 — Search configuration

Use a documented Indonesia-oriented configuration (Google domain, hl=id, gl=id) where supported. Persist the exact run configuration (domain, hl, gl, results per page, and maximum pages), generated URL for each observation, observation timestamp, and available non-identifying environment metadata (Python version/implementation, operating system, release, and machine architecture). Do not collect usernames, hostnames, or unrelated personal data. Locale parameters do not eliminate location or personalization effects.

### FR-04 — Search types

For each article, define separate observations for:
1. Exact title query (quoted title).
2. Target URL/domain diagnostic query (for example, a site: query).
3. Primary keyword query.

Measure the target URL's organic position for title and primary-keyword searches. The URL diagnostic query is an indexing clue only.

### FR-05 — SERP scope and position

Inspect no more than ten result pages per query. Record pages/results actually inspected. Count organic listings only; exclude ads and non-organic modules. Record page number and absolute organic position when the exact target is found.

The operator classifies results manually. If Google changes page structure, returns an unusual layout, blocks access, or organic listings cannot confidently be distinguished, record INCONCLUSIVE or BLOCKED. The MVP does not parse or scrape Google result pages.

### FR-06 — URL matching

Normalize scheme/host case and safe trailing-slash differences only. Do not silently equate different paths, query strings, or domains. Record redirects and canonical URL separately. Do not count a different URL as the target without a documented equivalence rule.

### FR-07 — Page QA

Open the supplied URL in an isolated browser context and record:
- Navigation success and final URL.
- HTTP response status when available.
- Page title and canonical URL when available.
- Main content presence and basic text length.
- Document load and runtime errors where observable.
- Image load summary where feasible.
- Document readiness, observable uncaught runtime/console errors, and the configured desktop viewport (1365×900). The MVP does not perform screenshot comparison or visual-regression analysis.

Page QA does not prove indexing. Optional scrolling is only a functional rendering check on owned/authorized pages, not a traffic or engagement simulation.

### FR-08 — Persistence

Store articles, runs, search observations, page QA observations, and report paths in SQLite. Store timestamps in UTC internally and display local time in reports.

### FR-09 — TXT reporting

Include run ID and timestamp, input article and keyword, search configuration and scope, per-query status and observed target position, page QA results, errors, blocks, limitations, and a cautious summary.

### FR-10 — Failure handling

Use explicit statuses: FOUND, NOT_FOUND_IN_SCOPE, BLOCKED, INCONCLUSIVE, PAGE_ERROR, PASS, and FAIL. Preserve partial results if a later step fails.

## Non-functional requirements

- Python on Fedora Linux.
- Playwright with Chromium for page QA.
- Lightweight local SQLite storage.
- No mandatory cloud service or API key for the MVP.
- Clear logs without secrets or unnecessary personal data.
- Unit tests for URL normalization, CSV validation, query construction, manual observation input/status semantics, persistence, migrations, and report generation.
- Browser integration tests use controlled local fixtures; live page QA is restricted to owned or explicitly authorized pages.
- Graceful shutdown and bounded timeouts.
- No bypass of CAPTCHA, access controls, or anti-automation restrictions.

## Operational constraints

Google may limit automated access to Search. The implementation must use only a collection approach permitted by applicable terms and must stop when blocked. A human-assisted/manual SERP capture workflow is the fallback; the design must not assume unrestricted automated Google scraping.

Search positions are observations for a particular time and environment, not universal rankings.
