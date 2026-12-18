# Project Overview

## Purpose

SEO Testing System is a local tool for repeatable, manual-run observations of search visibility for articles on websites owned or administered by the operator. It checks whether a supplied article URL appears for its exact title, a target-URL diagnostic query, and one primary keyword.

SERP observation uses user-initiated Google searches in a disposable Chromium Guest session. The application automatically captures screenshots and analyzes them locally with Tesseract OCR and Ollama Qwen3-VL. It also performs separate functional checks on article pages and writes plain-text reports.

## Problem statement

Search visibility is often checked manually and inconsistently. This project makes each check structured and comparable over time by recording the query, locale, timestamp, inspected pages, screenshot evidence, OCR/VLM confidence, observed URL, organic position, and limitations.

## MVP scope

### Included

- CSV input: one article, one URL, one primary keyword per row.
- Manual run initiation and manual query submission by the operator.
- Chromium Guest session with temporary local profile cleanup.
- Screenshot capture after expected Google SERP navigation.
- Local Tesseract OCR and Ollama Qwen3-VL visual classification.
- Manual pagination up to ten pages, with automatic screenshot capture.
- Deterministic organic position calculation and conservative URL matching.
- SQLite run history and screenshot evidence.
- Separate article Page QA.
- Plain-text reports with confidence and evidence paths.

### Excluded

- Google Search API, Search Console API, SERP API, or automated Google query submission.
- SERP DOM/HTML scraping.
- Automated pagination clicks or browser interaction with search results.
- CAPTCHA solving/bypass, stealth behavior, proxy rotation, or evasion.
- Guaranteed neutral/personalization-free search results.
- Definitive indexing claims based only on SERP or site: queries.
- Scheduled or unattended execution.
- Automated traffic generation or artificial dwell-time/engagement.

## Success criteria

1. Invalid CSV rows are rejected with actionable messages.
2. Each article is associated with exactly one primary keyword.
3. Every observation records query type, timestamp, locale, and actual inspected pages.
4. Screenshot, OCR, and VLM evidence are persisted locally and auditable.
5. Organic listings are distinguished from ads and non-organic modules conservatively.
6. A blocked or ambiguous search is never reported as not indexed.
7. Page QA results remain separate from search visibility results.
8. Reports are readable without special software and comparable across runs.

## Intended operator

The initial user is the owner/operator of the websites being tested. The tool is for controlled SEO diagnostics and website QA, not manipulation of search or advertising metrics.
