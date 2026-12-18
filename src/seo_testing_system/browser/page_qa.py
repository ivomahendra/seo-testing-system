"""Playwright page QA for owned or explicitly authorized article URLs."""

import json
import logging
from datetime import UTC, datetime

from seo_testing_system.browser.content_analysis import analyze_page_snapshot
from seo_testing_system.storage.repository import (
    load_page_completed_article_ids,
    load_run_articles,
    save_page_check,
)

LOGGER = logging.getLogger(__name__)

_SNAPSHOT_SCRIPT = """() => {
  const root = document.querySelector('article')
    || document.querySelector('main')
    || document.querySelector('[role="main"]')
    || document.body;
  const headings = Array.from(root.querySelectorAll('h1, h2, h3'));
  return {
    title: document.title || '',
    meta_description: document.querySelector('meta[name="description"]')?.content || '',
    canonical_url: document.querySelector('link[rel="canonical"]')?.href || '',
    main_text: (root.innerText || '').trim(),
    headings: headings.map((item) => item.tagName.toLowerCase() + ': ' + item.innerText.trim()),
    heading_tags: headings.map((item) => item.tagName.toLowerCase()),
    images: Array.from(root.querySelectorAll('img')).map((item) => ({
      alt: item.getAttribute('alt') || '',
      broken: item.complete && item.naturalWidth === 0
    })),
    links: Array.from(root.querySelectorAll('a[href]')).map((item) => item.href),
    document_ready_state: document.readyState
  };
}"""


def _checked_at() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _append_runtime_findings(
    findings: list[str],
    page_errors: list[str],
    console_errors: list[str],
    ready_state: str,
    load_completed: bool,
    viewport: dict[str, int] | None,
) -> None:
    """Add bounded browser diagnostics to the existing structured findings."""
    if load_completed and ready_state == "complete":
        findings.append("DOCUMENT_LOAD_COMPLETE")
    else:
        findings.append(f"DOCUMENT_LOAD_INCOMPLETE_READY_STATE_{ready_state.upper()}")

    if viewport:
        findings.append(
            f"DESKTOP_VIEWPORT_{viewport['width']}X{viewport['height']}"
        )
    else:
        findings.append("DESKTOP_VIEWPORT_UNAVAILABLE")

    for message in page_errors[:10]:
        findings.append(f"RUNTIME_PAGE_ERROR: {message[:300]}")
    for message in console_errors[:10]:
        findings.append(f"BROWSER_CONSOLE_ERROR: {message[:300]}")


def run_page_qa(
    database_path: str,
    run_id: str,
    *,
    headless: bool = True,
    timeout_ms: int = 30_000,
) -> tuple[int, int]:
    """Inspect each run article in a fresh ephemeral browser context."""
    articles = load_run_articles(database_path, run_id)
    if not articles:
        raise ValueError(f"Run {run_id!r} tidak memiliki artikel.")

    checked_ids = load_page_completed_article_ids(database_path, run_id)
    pending_articles = [
        article for article in articles if article["article_id"] not in checked_ids
    ]
    if not pending_articles:
        LOGGER.info("Semua artikel sudah memiliki hasil page QA; tidak ada yang diulang.")
        return 0, 0

    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            'Playwright belum terpasang. Jalankan: pip install -e ".[browser]" '
            "lalu: playwright install chromium"
        ) from exc

    saved = 0
    failed = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=headless)
        try:
            for article in pending_articles:
                checked_at = _checked_at()
                context = None
                try:
                    context = browser.new_context(
                        locale="id-ID",
                        timezone_id="Asia/Jakarta",
                        viewport={"width": 1365, "height": 900},
                    )
                    page = context.new_page()
                    page_errors: list[str] = []
                    console_errors: list[str] = []
                    page.on(
                        "pageerror",
                        lambda error, errors=page_errors: errors.append(str(error)),
                    )
                    page.on(
                        "console",
                        lambda message, errors=console_errors: errors.append(message.text)
                        if message.type == "error"
                        else None,
                    )
                    response = page.goto(
                        article["url"],
                        wait_until="domcontentloaded",
                        timeout=timeout_ms,
                    )
                    page.locator("body").wait_for(state="attached", timeout=timeout_ms)
                    try:
                        page.wait_for_load_state("load", timeout=min(timeout_ms, 5_000))
                        load_completed = True
                    except PlaywrightTimeoutError:
                        load_completed = False
                    snapshot = page.evaluate(_SNAPSHOT_SCRIPT)
                    analysis = analyze_page_snapshot(
                        snapshot, article["url"], article["keyword"]
                    )
                    findings = list(analysis.findings)
                    _append_runtime_findings(
                        findings,
                        page_errors,
                        console_errors,
                        snapshot.get("document_ready_state", "unknown"),
                        load_completed,
                        page.viewport_size,
                    )
                    http_status = response.status if response else None
                    if http_status is None:
                        status, error = "INCONCLUSIVE", "Tidak menerima response HTTP utama."
                    elif http_status >= 400:
                        status, error = "FAIL", f"HTTP {http_status}"
                    elif not analysis.content_detected:
                        status, error = "FAIL", "Konten utama tidak terdeteksi."
                    else:
                        status, error = "PASS", None

                    save_page_check(
                        database_path, run_id, article["article_id"],
                        status=status, checked_at=checked_at, http_status=http_status,
                        final_url=page.url, page_title=analysis.page_title,
                        canonical_url=analysis.canonical_url,
                        content_detected=analysis.content_detected,
                        meta_description=analysis.meta_description,
                        h1_count=analysis.h1_count,
                        heading_outline=json.dumps(analysis.heading_outline, ensure_ascii=False),
                        word_count=analysis.word_count,
                        estimated_reading_minutes=analysis.estimated_reading_minutes,
                        image_count=analysis.image_count, images_broken=analysis.images_broken,
                        images_missing_alt=analysis.images_missing_alt,
                        internal_link_count=analysis.internal_link_count,
                        external_link_count=analysis.external_link_count,
                        keyword_occurrences=analysis.keyword_occurrences,
                        findings=json.dumps(findings, ensure_ascii=False),
                        error=error,
                    )
                    saved += 1
                    if status != "PASS":
                        failed += 1
                    LOGGER.info(
                        "Page QA %s: %s (%d kata; estimasi baca %d menit)",
                        status, article["article_id"], analysis.word_count,
                        analysis.estimated_reading_minutes,
                    )
                except Exception as exc:
                    failed += 1
                    save_page_check(
                        database_path, run_id, article["article_id"],
                        status="PAGE_ERROR", checked_at=checked_at,
                        error=f"{type(exc).__name__}: {exc}"[:1000],
                    )
                    LOGGER.warning("Page QA gagal untuk %s: %s", article["article_id"], exc)
                finally:
                    if context is not None:
                        context.close()
        finally:
            browser.close()
    return saved, failed
