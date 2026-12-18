"""Construct a Google Indonesia search URL for manual inspection."""

from urllib.parse import urlencode


def build_google_search_url(query: str, locale: str = "id-ID") -> str:
    """Build a Google Search URL; locale parameters do not guarantee neutrality."""
    if not query.strip():
        raise ValueError("Query pencarian tidak boleh kosong.")
    language = "id" if locale.lower().startswith("id") else locale.split("-", 1)[0]
    country = "id" if language == "id" else language
    params = urlencode({"q": query, "hl": language, "gl": country, "num": "10"})
    return f"https://www.google.co.id/search?{params}"
