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
- seo_testing_system/browser/page_qa.py: Playwright Chromium lifecycle with a fresh ephemeral context for each owned/authorized article URL.
- seo_testing_system/browser/content_analysis.py: deterministic analysis of title, description, headings, body word count, reading-time estimate, images, links, and primary-keyword occurrences.
- seo_testing_system/storage/: SQLite schema, repositories, and migrations.
- seo_testing_system/reporting/: TXT report formatting.
- seo_testing_system/models.py: typed domain models and status enums.

## Search collection boundary

The MVP uses a sequential, human-assisted workflow. For every article in the run snapshot, the application builds three query URLs in the agreed order (exact title, URL diagnostic, primary keyword), opens one query at a time in the default browser, and waits for a configurable inspection delay (30 seconds by default). The operator then inspects the result pages and enters the observed status, pages inspected, organic listings inspected, target page/position, and matched URL. Each completed observation is persisted immediately. A full run of 18 articles therefore queues 54 queries; the operator does not need to create per-article CSV files.

The workflow displays overall query progress, skips article/query pairs already stored when resumed, and accepts q at any input prompt to pause safely. Invalid candidate URLs are saved as INCONCLUSIVE rather than aborting the whole run. It does not scrape Google result pages or automate CAPTCHA handling. CAPTCHA or access-denied responses are recorded as BLOCKED and the operator stops that observation.

Google URLs use the configured Indonesia-oriented domain and locale parameters. Each run snapshots the exact search configuration (domain, hl, gl, results per page, and maximum result pages) plus non-identifying runtime metadata (Python version/implementation, operating system/release, and machine architecture). Each search observation stores the exact generated URL and UTC observation timestamp. These settings do not guarantee neutral or location-independent results.

## Query definitions

- EXACT_TITLE: the article title enclosed in double quotes.
- URL_DIAGNOSTIC: a site: query scoped to the article host and path. Treat it as an indexing clue, not a keyword ranking measurement.
- PRIMARY_KEYWORD: the single primary keyword from the article snapshot.

## URL matching

Only scheme/host case and non-root trailing slash differences are normalized. Path case, query strings, fragments, and domains remain distinct. A candidate URL that differs from the article target is recorded as INCONCLUSIVE, not FOUND. Redirect and canonical equivalence are deferred to page QA.

## Article page QA

The `page-qa` command visits only article URLs from the immutable run snapshot. It launches Chromium and creates a fresh non-persistent browser context for each article, with Indonesian locale and Asia/Jakarta timezone. Closing the context discards its local cookies and storage. It does not clear server-side logs or Google-side history.

The inspector extracts the article/main content, title, meta description, canonical URL, heading outline, images, and links. It records document readiness, observable runtime/console errors, and the configured 1365×900 viewport. This is a bounded desktop page-load/content check, not screenshot-based visual regression testing. It calculates word count, estimated reading time at 200 words/minute, primary-keyword occurrences, internal/external link counts, missing image alt text, and broken-image signals. The article body is analyzed in memory and is not stored in SQLite; only metrics and findings are persisted. The estimated reading time is descriptive, not a forced browser dwell period or simulated engagement.

Only inspect websites owned by the user or for which explicit authorization exists. Do not use this command to visit Google search-result pages or automate Google SERP collection. A fresh context is isolated, not guaranteed neutral or unpersonalized.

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
- search_config_json
- environment_metadata_json

### search_observations
- id (primary key)
- run_id (foreign key)
- article_id (foreign key)
- query_type
- query_text
- search_url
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

- Record only pages and organic listings actually inspected.
- The maximum scope is ten pages per query.
- Do not retry CAPTCHA or access-denied responses automatically.
- Log run IDs and article IDs for traceability.
- Persist each completed observation so partial runs remain useful.
- Store raw HTML or screenshots only when necessary, with privacy-aware retention; never commit them to Git.
