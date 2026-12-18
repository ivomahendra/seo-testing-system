"""Core domain models and status vocabulary."""

from dataclasses import dataclass
from enum import StrEnum


class ObservationStatus(StrEnum):
    FOUND = "FOUND"
    NOT_FOUND_IN_SCOPE = "NOT_FOUND_IN_SCOPE"
    BLOCKED = "BLOCKED"
    INCONCLUSIVE = "INCONCLUSIVE"
    PAGE_ERROR = "PAGE_ERROR"
    PASS = "PASS"
    FAIL = "FAIL"


class QueryType(StrEnum):
    EXACT_TITLE = "EXACT_TITLE"
    URL_DIAGNOSTIC = "URL_DIAGNOSTIC"
    PRIMARY_KEYWORD = "PRIMARY_KEYWORD"


@dataclass(frozen=True, slots=True)
class Article:
    id: str
    title: str
    url: str
    keyword: str


@dataclass(frozen=True, slots=True)
class SearchObservation:
    article_id: str
    query_type: QueryType
    query_text: str
    status: ObservationStatus
    pages_inspected: int = 0
    organic_results_inspected: int = 0
    target_position: int | None = None
    target_page: int | None = None
    matched_url: str | None = None
    search_url: str | None = None
    screenshot_path: str | None = None
    confidence: float | None = None
    ocr_text: str | None = None
    analysis_json: str | None = None

    def __post_init__(self) -> None:
        if self.pages_inspected < 0 or self.organic_results_inspected < 0:
            raise ValueError("Jumlah halaman dan hasil yang diperiksa tidak boleh negatif.")
        if self.target_position is not None and self.target_position < 1:
            raise ValueError("Posisi organik harus dimulai dari 1.")
        if self.target_page is not None and self.target_page < 1:
            raise ValueError("Nomor halaman harus dimulai dari 1.")
        if (self.status == ObservationStatus.FOUND and self.target_position is None
                and self.query_type != QueryType.URL_DIAGNOSTIC):
            raise ValueError("Status FOUND untuk ranking wajib punya posisi organik.")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("Confidence harus berada pada rentang 0 sampai 1.")
