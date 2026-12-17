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
    Human-assisted SERP capture       Article Page QA
       |                                 |
       v                                 v
    Query Builder / URL Matcher       Playwright / Chromium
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

## Implemented modules

- seo_testing_system/cli.py: command-line entry point and manual run commands.
- seo_testing_system/config.py: validated configuration and defaults.
- seo_testing_system/input/: CSV parsing and validation.
- seo_testing_system/search/query_builder.py: three query types per article.
- seo_testing_system/search/search_url.py: Google Indonesia URL construction.
- seo_testing_system/search/manual_capture.py: interactive browser-assisted capture and incremental persistence.
- seo_testing_system/search/url_matcher.py: conservative URL comparison.
- seo_testing_system/browser/: planned Playwright lifecycle and page inspection for owned/authorized target pages.
- seo_testing_system/storage/: SQLite schema, repositories, and migrations.
- seo_testing_system/reporting/: TXT report formatting.
- seo_testing_system/models.py: typed domain models and status enums.

## Search collection boundary

The MVP uses a sequential, human-assisted workflow. For every article in the run snapshot, the application builds three query URLs in the agreed order (exact title, URL diagnostic, primary keyword), opens one query at a time in the default browser, and waits for a configurable inspection delay (30 seconds by default). The operator then inspects the result pages and enters the observed status, pages inspected, organic listings inspected, target page/position, and matched URL. Each completed observation is persisted immediately. A full run of 18 articles therefore queues 54 queries; the operator does not need to create per-article CSV files.

The workflow displays overall query progress, skips article/query pairs already stored when resumed, and accepts q at any input prompt to pause safely. Invalid candidate URLs are saved as INCONCLUSIVE rather than aborting the whole run. It does not scrape Google result pages or automate CAPTCHA handling. CAPTCHA or access-denied responses are recorded as BLOCKED and the operator stops that observation.

Google URLs use the Indonesia-oriented domain and hl=id, gl=id parameters. These settings do not guarantee neutral or location-independent results.

## Query definitions

- EXACT_TITLE: the article title enclosed in double quotes.
- URL_DIAGNOSTIC: a site: query scoped to the article host and path. Treat it as an indexing clue, not a keyword ranking measurement.
- PRIMARY_KEYWORD: the single primary keyword from the article snapshot.

## URL matching

Only scheme/host case and non-root trailing slash differences are normalized. Path case, query strings, fragments, and domains remain distinct. A candidate URL that differs from the article target is recorded as INCONCLUSIVE, not FOUND. Redirect and canonical equivalence are deferred to page QA.

## Browser context

A fresh isolated Playwright context is planned for each QA session. Do not reuse a signed-in personal browser profile. A fresh context is isolated, not guaranteed neutral or unpersonalized.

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

Position is entered by the operator as the one-based ordinal among confidently identified organic listings in the inspected result set. Ads and non-organic modules do not increment organic position. If the operator cannot confidently classify results, use INCONCLUSIVE. URL_DIAGNOSTIC positions are not keyword rankings.

## Reliability and observability

- Record only pages and organic listings actually inspected. The configurable delay is time for genuine operator inspection, not simulated engagement or a ranking manipulation technique.
- The maximum scope is ten pages per query.
- Do not retry CAPTCHA or access-denied responses automatically.
- Log run IDs and article IDs for traceability.
- Persist each completed observation so partial runs remain useful.
- Store raw HTML or screenshots only when necessary, with privacy-aware retention; never commit them to Git.
