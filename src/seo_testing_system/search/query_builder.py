"""Build the three agreed search queries for an article."""

from urllib.parse import urlsplit

from seo_testing_system.models import QueryType


def build_article_queries(article: dict[str, str]) -> list[tuple[QueryType, str]]:
    """Return title, URL-diagnostic, and primary-keyword queries in fixed order."""
    title = article["title"].strip()
    keyword = article["keyword"].strip()
    parsed = urlsplit(article["url"])
    if not parsed.hostname:
        raise ValueError(f"URL artikel tidak memiliki hostname: {article['url']}")
    url_query = f"site:{parsed.hostname}{parsed.path or '/'}"
    return [
        (QueryType.EXACT_TITLE, f'"{title}"'),
        (QueryType.URL_DIAGNOSTIC, url_query),
        (QueryType.PRIMARY_KEYWORD, keyword),
    ]
