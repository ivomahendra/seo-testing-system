"""Default, batasan, dan konfigurasi pengukuran."""

from dataclasses import dataclass

APP_NAME = "SEO Testing System"
DEFAULT_GOOGLE_DOMAIN = "https://www.google.co.id"
DEFAULT_LANGUAGE = "id"
DEFAULT_COUNTRY = "id"
MAX_RESULT_PAGES = 10


@dataclass(frozen=True, slots=True)
class SearchConfig:
    google_domain: str = DEFAULT_GOOGLE_DOMAIN
    language: str = DEFAULT_LANGUAGE
    country: str = DEFAULT_COUNTRY
    max_pages: int = MAX_RESULT_PAGES

    def __post_init__(self) -> None:
        if not 1 <= self.max_pages <= MAX_RESULT_PAGES:
            raise ValueError(f"max_pages harus di antara 1 dan {MAX_RESULT_PAGES}.")
