# Architecture

## High-level flow

    CSV -> Validation -> Immutable Run Snapshot
                              |
                  +-----------+-----------+
                  |                       |
           User-initiated SERP         Article Page QA
                  |                       |
           Chromium Guest              Playwright
                  |                       |
              Screenshot              Page snapshot
                  |                       |
             +----+-----+             Deterministic QA
             |          |
            OCR       Qwen3-VL
             |          |
             +----+-----+
                  |
       Deterministic evidence validation
                  |
             SQLite repository
                  |
              TXT report

## Modules

- cli.py: validation, run creation, Guest SERP capture, Page QA, workflow, reports.
- search/query_builder.py: exact title, URL diagnostic, primary keyword.
- search/search_url.py: recorded Google query URL and query normalization. The application never navigates to generated query URLs.
- browser/guest_session.py: temporary Chromium Guest profile, top-level URL observation, screenshot capture.
- search/ocr.py: local Tesseract TSV OCR and confidence.
- search/vision_analyzer.py: local Ollama request, strict JSON parsing, OCR cross-check, URL validation, organic position calculation.
- search/manual_capture.py: manual query/pagination orchestration, screenshot evidence, persistence, resume.
- search/url_matcher.py: conservative URL comparison.
- browser/page_qa.py: independent Page QA for owned/authorized article URLs.
- storage/: SQLite schema, additive migrations, repositories.
- reporting/txt_report.py: report with confidence and evidence paths.

## Google Search boundary

The application does not submit queries, click result links, click pagination, read Google DOM/HTML, or use Google APIs. The operator types each query and moves between result pages manually in Chromium Guest. The application observes top-level URL metadata to verify query and page offset, then captures a screenshot. OCR and local VLM interpret screenshot pixels only.

A temporary profile is created for each capture session. Closing Chromium and deleting that directory clears local cookies and browser storage in the temporary profile. It does not delete Google server logs, ISP/network logs, or remote service history. Guest mode does not guarantee unbiased SERPs.

If CAPTCHA, unusual-traffic, or access-denied content is detected, save BLOCKED and stop. No retry loop, CAPTCHA solver, stealth mode, proxy rotation, or access-control bypass exists.

## Visual analysis and ranking

Tesseract supplies text evidence and OCR confidence. Qwen3-VL classifies visible blocks in top-to-bottom order as organic, ad, other, or uncertain. The VLM is advisory: Python validates titles and visible URLs against OCR text, rejects low-confidence/unsupported blocks, applies conservative URL matching, and calculates position from verified organic listings. An uncertain block before the target makes ranking INCONCLUSIVE because it could change the ordinal.

The target URL must match host, path, query, and fragment under the conservative URL matcher. Breadcrumbs that do not expose enough path information cannot establish a match. No rank is accepted from an AI-generated rank field.

Each query observation stores screenshots, OCR text, VLM JSON, confidence, page count, organic count, target page/position, and generated query URL. Evidence is local under data/evidence/<run-id>/ and excluded from Git.

Query types:
- EXACT_TITLE: quoted article title; ranking may be measured.
- URL_DIAGNOSTIC: site-scoped URL query; appearance is an indexing clue, never a keyword rank.
- PRIMARY_KEYWORD: primary keyword; ranking may be measured.

The operator may inspect up to the configured maximum (1–10) pages. Pagination is manual; the expected Google start offset is verified before a screenshot is accepted. Only captured pages count as inspected.

## Browser lifecycle

SERP capture uses a disposable visible Chromium Guest profile. The user manually opens each query; the program captures screenshots. It never reuses the user's default browser profile. The temporary profile is removed on completion, pause, error, or interruption.

Page QA is separate. It uses fresh non-persistent Playwright contexts for article URLs from the immutable run snapshot and must only inspect owned/authorized sites.

## Persistence and reliability

SQLite stores articles, immutable run snapshots, runs, search observations, Page QA checks, and report paths. Additive migrations preserve earlier databases. Screenshot paths, confidence, OCR text, and VLM analysis are persisted.

Each query is saved immediately after its captured pages are analyzed. Previously saved article/query pairs are skipped on resume. A timeout before the first screenshot pauses without inventing a result. OCR/VLM failure stops the command while earlier observations remain. CAPTCHA/access denied is BLOCKED. Ambiguous classification or URL matching is INCONCLUSIVE. NOT_FOUND_IN_SCOPE does not mean NOT_INDEXED.
