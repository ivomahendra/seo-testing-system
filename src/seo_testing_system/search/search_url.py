"""Construct and describe the Google Search configuration used for manual inspection."""

import re
from urllib.parse import urlencode

from seo_testing_system.config import DEFAULT_GOOGLE_DOMAIN


def normalize_query(value: str) -> str:
    """Normalize whitespace and quote variants when matching a manually entered query."""
    return re.sub(r"\s+", " ", value.strip().replace("“", '"').replace("”", '"')).strip('"').casefold()


def build_search_configuration(locale: str = "id-ID", max_pages: int = 10) -> dict[str, str | int]:
    """Return the exact supported search parameters recorded for a run."""
    language = "id" if locale.lower().startswith("id") else locale.split("-", 1)[0]
    country = "id" if language == "id" else language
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
