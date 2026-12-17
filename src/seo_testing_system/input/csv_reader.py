"""Strict CSV input validation for article records."""

import csv
from pathlib import Path
from urllib.parse import urlsplit

from seo_testing_system.models import Article

REQUIRED_COLUMNS = ("id", "title", "url", "keyword")


class CSVValidationError(ValueError):
    """Raised when the article CSV is invalid."""


def _validate_url(value: str, row_number: int) -> str:
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        _ = parsed.port  # Access validates that a supplied port is numeric and in range.
    except ValueError as exc:
        raise CSVValidationError(f"Baris {row_number}: format URL tidak valid.") from exc
    if parsed.scheme.lower() not in {"http", "https"} or not hostname:
        raise CSVValidationError(
            f"Baris {row_number}: URL harus memakai http:// atau https:// dan punya hostname."
        )
    if any(character.isspace() for character in value):
        raise CSVValidationError(f"Baris {row_number}: URL tidak boleh mengandung spasi.")
    return value


def load_articles(path: str | Path) -> list[Article]:
    """Load UTF-8 (with optional BOM) CSV and validate all rows."""
    csv_path = Path(path)
    try:
        handle = csv_path.open("r", encoding="utf-8-sig", newline="")
    except OSError as exc:
        raise CSVValidationError(f"Gagal membuka file CSV: {exc}") from exc

    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise CSVValidationError("CSV kosong atau header tidak ditemukan.")

        headers = [name.strip() for name in reader.fieldnames if name]
        reader.fieldnames = headers
        missing = [column for column in REQUIRED_COLUMNS if column not in headers]
        if missing:
            raise CSVValidationError(f"Kolom wajib belum ada: {', '.join(missing)}")

        articles: list[Article] = []
        seen_ids: set[str] = set()
        for row_number, row in enumerate(reader, start=2):
            values = {key: (row.get(key) or "").strip() for key in REQUIRED_COLUMNS}
            if not any(values.values()):
                continue
            empty = [key for key, value in values.items() if not value]
            if empty:
                raise CSVValidationError(
                    f"Baris {row_number}: kolom wajib kosong: {', '.join(empty)}."
                )
            if values["id"] in seen_ids:
                raise CSVValidationError(
                    f"Baris {row_number}: ID artikel duplikat: {values['id']}."
                )
            seen_ids.add(values["id"])
            _validate_url(values["url"], row_number)
            articles.append(Article(**values))

        if not articles:
            raise CSVValidationError("CSV tidak berisi artikel yang bisa diproses.")
        return articles
