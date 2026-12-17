# Architecture

## High-level components

    CSV Input
       |
       v
    Input Validator
       |
       v
    Run Controller ----------------------+
       |                                 |
       v                                 v
    Search Observation Workflow      Article Page QA
       |                                 |
       v                                 v
    Search Adapter                   Playwright / Chromium
       |                                 |
       v                                 |
    SERP Result Parser                   |
       |                                 |
       +---------------+-----------------+
                       |
                       v
                 Result Repository
                       |
                  SQLite Store
                       |
                       v
                 TXT Report Writer

## Proposed modules

- app/main.py: command-line entry point and manual run orchestration.
- app/config.py: validated configuration and defaults.
- app/input/: CSV parsing and validation.
- app/search/: search adapter interface, query builder, SERP parser, URL matcher, and rank calculator.
- app/browser/: Playwright lifecycle and page inspection for owned/authorized target pages.
- app/storage/: SQLite schema, repositories, and migrations.
- app/reporting/: TXT report formatting.
- app/models/: typed domain models and status enums.

## Search adapter boundary

Search collection is isolated behind an interface so compliant alternatives can be supported without rewriting ranking and reporting layers.

The adapter may support a human-assisted workflow where the operator opens Search, confirms query/results, and the application records the evidence. Automated collection is enabled only where permitted. CAPTCHA or access-denied responses terminate that search attempt; the system must not attempt evasion.

## Browser context

Use a fresh isolated Playwright context for each QA session. Do not reuse a signed-in personal browser profile. This provides session isolation but does not guarantee neutral search results or remove network/location-based variation.

## Initial data model

### articles
- id (primary key)
- title
- url
- keyword
- created_at

### runs
- id (primary key)
- started_at
- completed_at
- locale
- search_scope_pages
- status
- app_version

### search_observations
- id (primary key)
- run_id (foreign key)
- article_id (foreign key)
- query_type
- query_text
- status
- pages_inspected
- organic_results_inspected
- target_position
- target_page
- matched_url
- observed_at
- notes

### page_checks
- id (primary key)
- run_id (foreign key)
- article_id (foreign key)
- status
- http_status
- final_url
- page_title
- canonical_url
- content_detected
- checked_at
- error

## Position calculation

Position is the one-based ordinal among confidently identified organic listings in the inspected result set. Ads and non-organic modules do not increment organic position. If the parser cannot reliably classify a result, do not guess; mark the observation inconclusive.

## Reliability and observability

- Use explicit timeouts and bounded retries only for transient network failures.
- Do not retry CAPTCHA or access-denied responses automatically.
- Log run IDs and article IDs for traceability.
- Persist each completed observation so partial runs remain useful.
- Store raw HTML or screenshots only when necessary, with privacy-aware retention; never commit them to Git.
