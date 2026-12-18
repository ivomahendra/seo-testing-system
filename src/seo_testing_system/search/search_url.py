"""Construct and describe the Google Search configuration used for manual inspection."""

import re
from urllib.parse import urlencode

from seo_testing_system.config import DEFAULT_COUNTRY, DEFAULT_GOOGLE_DOMAIN


def normalize_query(value: str) -> str:
    """Normalize whitespace, case, and typographic quotes without changing query operators."""
    normalized = value.strip().replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", normalized).casefold()


def build_search_configuration(locale: str = "id-ID", max_pages: int = 10) -> dict[str, str | int]:
    """Return the exact supported search parameters recorded for a run."""
    parts = [part for part in re.split(r"[-_]", locale.strip()) if part]
    language = parts[0].lower() if parts else "id"
    country = next(
        (part.lower() for part in reversed(parts[1:]) if len(part) == 2 and part.isalpha()),
        DEFAULT_COUNTRY,
    )
    return {
        "google_domain": DEFAULT_GOOGLE_DOMAIN,
        "locale": locale,
        "hl": language,
        "gl": country,
        "results_per_page": 10,
        "max_result_pages": max_pages,
    }


def build_google_search_url(query: str, locale: str = "id-ID") -> str:
    """Build a Google Search URL; locale parameters do not guarantee neutrality."""
    if not query.strip():
        raise ValueError("Query pencarian tidak boleh kosong.")
    config = build_search_configuration(locale)
    params = urlencode(
        {"q": query, "hl": config["hl"], "gl": config["gl"], "num": str(config["results_per_page"])}
    )
    return f"{config['google_domain']}/search?{params}"
