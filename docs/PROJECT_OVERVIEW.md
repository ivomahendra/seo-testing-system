# Project Overview

## Purpose

SEO Testing System is a local tool for repeatable, manual-run observations of search visibility for articles on websites owned or administered by the operator. It checks whether a supplied article URL appears for its exact title, a target-URL diagnostic query, and one primary keyword.

It also performs separate functional checks on the article page and writes a plain-text report.

## Problem statement

Search visibility is often checked manually and inconsistently. This project makes each check structured and comparable over time by recording the query, locale, timestamp, inspected scope, observed URL, organic position, and limitations.

## MVP scope

### Included

- CSV input: one article, one URL, one primary keyword per row.
- Manual start; no background scheduler.
- Google Search observations configured for Indonesia.
- Up to ten result pages, where accessible and permitted.
- Exact target URL matching and organic-position recording.
- Separate article page QA.
- SQLite run history.
- Plain-text reports.
- Clear blocked, inconclusive, and not-found statuses.

### Excluded

- Automated traffic generation or engagement simulation.
- Artificial dwell-time or scrolling intended to influence ranking.
- CAPTCHA solving or bypass, stealth behavior, proxy rotation, or evasion.
- Guaranteed neutral/personalization-free search results.
- Definitive indexing claims based only on SERP or site: queries.
- Search Console API integration in the MVP.
- Local AI integration in the MVP.
- Scheduled or unattended execution.

## Success criteria

1. Invalid CSV rows are rejected with actionable messages.
2. Each article is associated with exactly one primary keyword.
3. Every search observation records query type, timestamp, locale, and actual inspected scope.
4. Organic listings are distinguished from ads and non-organic modules.
5. A blocked or ambiguous search is never reported as not indexed.
6. Page QA results remain separate from search visibility results.
7. Reports are readable without special software and comparable across runs.

## Intended operator

The initial user is the owner/operator of the websites being tested. The tool is for controlled SEO diagnostics and website QA, not manipulation of search or advertising metrics.
