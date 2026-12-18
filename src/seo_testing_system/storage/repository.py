"""Persistence helpers for articles, runs, and observations."""

import json
import platform
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from seo_testing_system.models import Article, SearchObservation
from seo_testing_system.search.search_url import build_search_configuration


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now(UTC).isoformat(timespec="seconds")


@contextmanager
def connect_database(path: str | Path) -> Iterator[sqlite3.Connection]:
    """Open SQLite with foreign-key enforcement and guaranteed cleanup."""
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def create_run(
    path: str | Path,
    articles: list[Article],
    app_version: str,
    locale: str = "id-ID",
    search_scope_pages: int = 10,
    run_id: str | None = None,
) -> str:
    """Persist input articles and create a manually initiated run."""
    if not articles:
        raise ValueError("Run harus memiliki minimal satu artikel.")
    if not 1 <= search_scope_pages <= 10:
        raise ValueError("search_scope_pages harus di antara 1 dan 10.")

    identifier = run_id or str(uuid4())
    now = utc_now()
    search_config = build_search_configuration(locale, search_scope_pages)
    environment_metadata = {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "operating_system": platform.system(),
        "os_release": platform.release(),
        "machine": platform.machine(),
    }
    with connect_database(path) as connection:
        connection.executemany(
            """
            INSERT INTO articles (id, title, url, keyword)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                url = excluded.url,
                keyword = excluded.keyword
            """,
            [(item.id, item.title, item.url, item.keyword) for item in articles],
        )
        connection.execute(
            """
            INSERT INTO runs (
                id, started_at, locale, search_scope_pages, status, app_version,
                search_config_json, environment_metadata_json
            )
            VALUES (?, ?, ?, ?, 'RUNNING', ?, ?, ?)
            """,
            (
                identifier, now, locale, search_scope_pages, app_version,
                json.dumps(search_config, ensure_ascii=False, sort_keys=True),
                json.dumps(environment_metadata, ensure_ascii=False, sort_keys=True),
            ),
        )
        connection.executemany(
            """
            INSERT INTO run_articles (run_id, article_id, title, url, keyword)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (identifier, item.id, item.title, item.url, item.keyword)
                for item in articles
            ],
        )
    return identifier


def finish_run(
    path: str | Path,
    run_id: str,
    status: str = "COMPLETED",
    report_path: str | None = None,
) -> None:
    """Mark a run as finished and optionally store its report path."""
    if status not in {"COMPLETED", "PARTIAL", "FAILED"}:
        raise ValueError("Status run harus COMPLETED, PARTIAL, atau FAILED.")
    with connect_database(path) as connection:
        cursor = connection.execute(
            """
            UPDATE runs
            SET completed_at = ?, status = ?, report_path = ?
            WHERE id = ?
            """,
            (utc_now(), status, report_path, run_id),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Run tidak ditemukan: {run_id}")


def set_report_path(path: str | Path, run_id: str, report_path: str) -> None:
    """Associate a generated report with a run without changing its status."""
    with connect_database(path) as connection:
        cursor = connection.execute(
            "UPDATE runs SET report_path = ? WHERE id = ?",
            (report_path, run_id),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Run tidak ditemukan: {run_id}")


def _require_run_article(
    connection: sqlite3.Connection, run_id: str, article_id: str
) -> None:
    """Ensure an observation belongs to the article snapshot for this run."""
    run_exists = connection.execute(
        "SELECT 1 FROM runs WHERE id = ?", (run_id,)
    ).fetchone()
    article_exists = connection.execute(
        "SELECT 1 FROM articles WHERE id = ?", (article_id,)
    ).fetchone()
    # Let SQLite enforce foreign keys for unknown runs or articles.
    if run_exists is None or article_exists is None:
        return

    row = connection.execute(
        "SELECT 1 FROM run_articles WHERE run_id = ? AND article_id = ?",
        (run_id, article_id),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Artikel {article_id!r} tidak termasuk dalam run {run_id!r}."
        )


def save_search_observation(
    path: str | Path,
    run_id: str,
    observation: SearchObservation,
    observed_at: str | None = None,
    notes: str | None = None,
) -> int:
    """Persist one completed search observation for an article in the run."""
    with connect_database(path) as connection:
        _require_run_article(connection, run_id, observation.article_id)
        cursor = connection.execute(
            """
            INSERT INTO search_observations (
                run_id, article_id, query_type, query_text, search_url, status,
                pages_inspected, organic_results_inspected, target_position,
                target_page, matched_url, observed_at, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                observation.article_id,
                observation.query_type.value,
                observation.query_text,
                observation.search_url,
                observation.status.value,
                observation.pages_inspected,
                observation.organic_results_inspected,
                observation.target_position,
                observation.target_page,
                observation.matched_url,
                observed_at or utc_now(),
                notes,
            ),
        )
        return int(cursor.lastrowid)


def load_run_articles(path: str | Path, run_id: str) -> list[dict]:
    """Load the immutable article snapshots in their original input order."""
    with connect_database(path) as connection:
        run = connection.execute("SELECT 1 FROM runs WHERE id = ?", (run_id,)).fetchone()
        if run is None:
            raise ValueError(f"Run tidak ditemukan: {run_id}")
        rows = connection.execute(
            """
            SELECT article_id, title, url, keyword
            FROM run_articles WHERE run_id = ? ORDER BY rowid
            """,
            (run_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def save_page_check(
    path: str | Path,
    run_id: str,
    article_id: str,
    *,
    status: str,
    checked_at: str | None = None,
    http_status: int | None = None,
    final_url: str | None = None,
    page_title: str | None = None,
    canonical_url: str | None = None,
    content_detected: bool | None = None,
    meta_description: str | None = None,
    h1_count: int | None = None,
    heading_outline: str | None = None,
    word_count: int | None = None,
    estimated_reading_minutes: int | None = None,
    image_count: int | None = None,
    images_broken: int | None = None,
    images_missing_alt: int | None = None,
    internal_link_count: int | None = None,
    external_link_count: int | None = None,
    keyword_occurrences: int | None = None,
    findings: str | None = None,
    error: str | None = None,
) -> int:
    """Persist one page QA result without coupling storage to a browser."""
    if status not in {"PASS", "FAIL", "PAGE_ERROR", "INCONCLUSIVE"}:
        raise ValueError("Status page check tidak dikenal.")
    with connect_database(path) as connection:
        _require_run_article(connection, run_id, article_id)
        cursor = connection.execute(
            """
            INSERT INTO page_checks (
                run_id, article_id, status, http_status, final_url, page_title,
                canonical_url, content_detected, checked_at, error,
                meta_description, h1_count, heading_outline, word_count,
                estimated_reading_minutes, image_count, images_broken, images_missing_alt,
                internal_link_count, external_link_count, keyword_occurrences, findings
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                article_id,
                status,
                http_status,
                final_url,
                page_title,
                canonical_url,
                None if content_detected is None else int(content_detected),
                checked_at or utc_now(),
                error,
                meta_description,
                h1_count,
                heading_outline,
                word_count,
                estimated_reading_minutes,
                image_count,
                images_broken,
                images_missing_alt,
                internal_link_count,
                external_link_count,
                keyword_occurrences,
                findings,
            ),
        )
        return int(cursor.lastrowid)


def load_run_report_data(path: str | Path, run_id: str) -> dict:
    """Load a consistent, report-ready snapshot for one run."""
    with connect_database(path) as connection:
        run = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if run is None:
            raise ValueError(f"Run tidak ditemukan: {run_id}")
        articles = connection.execute(
            """
            SELECT ra.article_id AS id, ra.title, ra.url, ra.keyword
            FROM run_articles AS ra
            WHERE ra.run_id = ? ORDER BY ra.article_id
            """,
            (run_id,),
        ).fetchall()
        search = connection.execute(
            """
            SELECT s.*, ra.title AS article_title, ra.url AS article_url, ra.keyword
            FROM search_observations AS s
            JOIN run_articles AS ra
                ON ra.run_id = s.run_id AND ra.article_id = s.article_id
            WHERE s.run_id = ? ORDER BY s.id
            """,
            (run_id,),
        ).fetchall()
        pages = connection.execute(
            """
            SELECT p.*, ra.title AS article_title, ra.url AS article_url, ra.keyword
            FROM page_checks AS p
            JOIN run_articles AS ra
                ON ra.run_id = p.run_id AND ra.article_id = p.article_id
            WHERE p.run_id = ? ORDER BY p.id
            """,
            (run_id,),
        ).fetchall()
    return {
        "run": dict(run),
        "articles": [dict(item) for item in articles],
        "search_observations": [dict(item) for item in search],
        "page_checks": [dict(item) for item in pages],
    }


def load_page_checked_article_ids(path: str | Path, run_id: str) -> set[str]:
    """Return article IDs that already have a persisted page QA result."""
    with connect_database(path) as connection:
        rows = connection.execute(
            "SELECT DISTINCT article_id FROM page_checks WHERE run_id = ?",
            (run_id,),
        ).fetchall()
    return {str(row["article_id"]) for row in rows}
