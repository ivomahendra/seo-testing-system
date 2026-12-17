"""Deterministic SEO and content analysis for an extracted article snapshot."""

from dataclasses import asdict, dataclass
import math
from urllib.parse import urlparse


@dataclass(frozen=True, slots=True)
class PageAnalysis:
    page_title: str
    meta_description: str | None
    canonical_url: str | None
    h1_count: int
    heading_outline: list[str]
    word_count: int
    estimated_reading_minutes: int
    image_count: int
    images_broken: int
    images_missing_alt: int
    internal_link_count: int
    external_link_count: int
    keyword_occurrences: int
    content_detected: bool
    findings: list[str]

    def to_storage(self) -> dict:
        return asdict(self)


def _same_host(left: str, right: str) -> bool:
    left_host = (urlparse(left).hostname or "").casefold()
    right_host = (urlparse(right).hostname or "").casefold()
    return bool(left_host and right_host and left_host == right_host)


def analyze_page_snapshot(snapshot: dict, target_url: str, keyword: str) -> PageAnalysis:
    """Analyze page signals without persisting the article body."""
    title = (snapshot.get("title") or "").strip()
    description = (snapshot.get("meta_description") or "").strip() or None
    canonical = (snapshot.get("canonical_url") or "").strip() or None
    text = (snapshot.get("main_text") or "").strip()
    headings = [str(item).strip() for item in snapshot.get("headings", []) if str(item).strip()]
    heading_tags = snapshot.get("heading_tags", [])
    images = snapshot.get("images", [])
    links = snapshot.get("links", [])
    words = len(text.split())
    reading_minutes = math.ceil(words / 200) if words else 0
    keyword_count = text.casefold().count(keyword.casefold()) if keyword.strip() else 0
    internal_links = sum(1 for item in links if _same_host(item, target_url))
    external_links = sum(1 for item in links if item and not _same_host(item, target_url))
    missing_alt = sum(1 for item in images if not str(item.get("alt") or "").strip())
    broken_images = sum(1 for item in images if item.get("broken") is True)
    h1_count = sum(1 for item in heading_tags if item == "h1")
    findings: list[str] = []

    if not title:
        findings.append("PAGE_TITLE_MISSING")
    if not description:
        findings.append("META_DESCRIPTION_MISSING")
    if h1_count == 0:
        findings.append("H1_MISSING")
    elif h1_count > 1:
        findings.append("MULTIPLE_H1")
    if not text:
        findings.append("MAIN_CONTENT_MISSING")
    if missing_alt:
        findings.append("IMAGES_WITHOUT_ALT")
    if broken_images:
        findings.append("BROKEN_IMAGES")
    if keyword.strip() and keyword_count == 0:
        findings.append("PRIMARY_KEYWORD_NOT_FOUND_IN_MAIN_CONTENT")
    if canonical and not _same_host(canonical, target_url):
        findings.append("CANONICAL_HOST_DIFFERS_FROM_TARGET")

    return PageAnalysis(
        page_title=title,
        meta_description=description,
        canonical_url=canonical,
        h1_count=h1_count,
        heading_outline=headings,
        word_count=words,
        estimated_reading_minutes=reading_minutes,
        image_count=len(images),
        images_broken=broken_images,
        images_missing_alt=missing_alt,
        internal_link_count=internal_links,
        external_link_count=external_links,
        keyword_occurrences=keyword_count,
        content_detected=bool(text),
        findings=findings,
    )
