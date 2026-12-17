"""Conservative URL comparison for manually captured organic results."""

from urllib.parse import urlsplit, urlunsplit


def normalize_comparable_url(url: str) -> str:
    """Normalize only scheme/host case and a non-root trailing slash."""
    parsed = urlsplit(url.strip())
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"URL tidak valid untuk pencocokan: {url}")
    # Preserve port, path case, query string, and fragment; do not collapse distinct URLs.
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    if path != "/":
        path = path.rstrip("/")
    return urlunsplit((parsed.scheme.lower(), netloc, path, parsed.query, parsed.fragment))


def urls_match(target_url: str, result_url: str) -> bool:
    """Return true only when conservatively normalized URLs are identical."""
    return normalize_comparable_url(target_url) == normalize_comparable_url(result_url)
