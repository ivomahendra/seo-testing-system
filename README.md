# SEO Testing System

A local, manual-run SEO research and website QA tool for checking whether owned website articles appear in Google Search and recording observed organic positions.

**Status:** Planning and documentation baseline. Application code has not been implemented.

## Goals

- Accept a CSV list of articles, each with one target URL and exactly one primary keyword.
- Check exact-title, target-URL diagnostic, and primary-keyword search visibility.
- Record the observed organic position when the target URL appears in the inspected results.
- Perform separate functional checks on the article page.
- Produce plain-text reports and retain local test history.

## Measurement limitations and responsible use

- Not found in inspected results does **not** prove that Google has not indexed a URL.
- A site: query is a diagnostic signal, not authoritative indexing confirmation.
- Search results vary by location, language, device, time, network, and personalization. Record the configuration and timestamp.
- Search Console URL Inspection is an optional authoritative follow-up for an owned, verified property; its API is not required for the MVP.
- Automated querying or scraping of Google may be restricted by Google's terms and anti-automation systems. Only use collection methods permitted by applicable terms. Stop on CAPTCHA, access denial, or blocking. Never bypass CAPTCHA or access controls. If automated collection is not permitted or is blocked, use a human-assisted/manual result-capture workflow or an approved data source.
- Page QA is separate from indexing and ranking. Do not simulate visits, dwell time, or scrolling to manipulate traffic, engagement, advertising metrics, or rankings. Optional scrolling is limited to functional rendering checks on owned/authorized pages.

## MVP configuration

| Area | Decision |
|---|---|
| Runtime | Local Fedora Linux |
| Language | Python |
| Browser QA | Playwright + Chromium |
| Search | Google Search, Indonesia-oriented locale |
| Session | Fresh isolated browser context; no signed-in Google account |
| Search scope | Maximum 10 result pages, subject to accessible results |
| Execution | Manual, once per session |
| Input | CSV |
| Local history | SQLite |
| Output | TXT |
| AI | Not required for MVP |

An isolated Playwright context is not a guarantee of neutral or unpersonalized results. Location and network characteristics still matter.

## Input format

Example: data/articles.example.csv

    id,title,url,keyword
    article-001,"Learning Python for Beginners",https://example.com/learn-python,"learn python"
    article-002,"Introduction to Local AI",https://example.com/local-ai,"local AI"

One row represents one article and exactly one primary keyword. Validate unique IDs, valid HTTP(S) URLs, and non-empty fields.

## Planned workflow

1. Load and validate CSV.
2. Create a run record with timestamp and search configuration.
3. Perform title, URL-diagnostic, and keyword visibility checks using a compliant collection method.
4. Identify the exact target URL among organic results; distinguish organic listings from ads and other SERP features.
5. Record observed page and organic position, or a precise non-success status.
6. Run separate functional checks against the supplied article URL.
7. Persist observations in SQLite.
8. Generate a TXT report.

## Status vocabulary

- FOUND — exact target URL observed in inspected organic results.
- NOT_FOUND_IN_SCOPE — target not observed within the results actually inspected.
- BLOCKED — search access was blocked or challenged.
- INCONCLUSIVE — results could not be interpreted reliably.
- PAGE_ERROR — target page could not be loaded or returned an error.
- PASS / FAIL — functional page-check outcomes.

## Documentation

- Project overview: docs/PROJECT_OVERVIEW.md
- Requirements: docs/REQUIREMENTS.md
- Architecture: docs/ARCHITECTURE.md
- Technical decisions: docs/TECHNICAL_DECISIONS.md
- Development roadmap: docs/DEVELOPMENT_ROADMAP.md

## Development principles

Measurement accuracy over automation volume. Explicit uncertainty over unsupported conclusions. Separate search visibility from page QA. No CAPTCHA bypass, stealth/evasion features, proxy rotation, or engagement manipulation. Keep the MVP lightweight and testable; local AI is deferred until a concrete need exists.

## License

No open-source license has been selected. Until a license is added, all rights are reserved by the repository owner.
