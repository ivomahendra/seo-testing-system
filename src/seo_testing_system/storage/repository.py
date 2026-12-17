"""Persistence helpers for articles, runs, and observations."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from seo_testing_system.models import Article, SearchObservation


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def connect_database(path: str | Path) -> sqlite3.Connection:
    """Open SQLite with foreign-key enforcement enabled."""
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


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
            INSERT INTO runs (id, started_at, locale, search_scope_pages, status, app_version)
            VALUES (?, ?, ?, ?, 'RUNNING', ?)
            """,
            (identifier, now, locale, search_scope_pages, app_version),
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


def save_search_observation(
    path: str | Path,
    run_id: str,
    observation: SearchObservation,
    observed_at: str | None = None,
    notes: str | None = None,
) -> int:
    """Persist one completed search observation."""
    with connect_database(path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO search_observations (
                run_id, article_id, query_type, query_text, status,
                pages_inspected, organic_results_inspected, target_position,
                target_page, matched_url, observed_at, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                observation.article_id,
                observation.query_type.value,
                observation.query_text,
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
    error: str | None = None,
) -> int:
    """Persist one page QA result without coupling storage to a browser."""
    if status not in {"PASS", "FAIL", "PAGE_ERROR", "INCONCLUSIVE"}:
        raise ValueError("Status page check tidak dikenal.")
    with connect_database(path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO page_checks (
                run_id, article_id, status, http_status, final_url, page_title,
                canonical_url, content_detected, checked_at, error
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            SELECT DISTINCT a.*
            FROM articles AS a
            LEFT JOIN search_observations AS s
                ON s.article_id = a.id AND s.run_id = ?
            LEFT JOIN page_checks AS p
                ON p.article_id = a.id AND p.run_id = ?
            WHERE a.id IN (
                SELECT article_id FROM search_observations WHERE run_id = ?
                UNION
                SELECT article_id FROM page_checks WHERE run_id = ?
            )
            ORDER BY a.id
            """,
            (run_id, run_id, run_id, run_id),
        ).fetchall()
        search = connection.execute(
            """
            SELECT s.*, a.title AS article_title, a.url AS article_url, a.keyword
            FROM search_observations AS s
            JOIN articles AS a ON a.id = s.article_id
            WHERE s.run_id = ? ORDER BY s.id
            """,
            (run_id,),
        ).fetchall()
        pages = connection.execute(
            """
            SELECT p.*, a.title AS article_title, a.url AS article_url, a.keyword
            FROM page_checks AS p
            JOIN articles AS a ON a.id = p.article_id
            WHERE p.run_id = ? ORDER BY p.id
            """,
            (run_id,),
        ).fetchall()
        # Runs created before any observation still need their input article list.
        if not articles:
            articles = connection.execute(
                """
                SELECT a.* FROM articles AS a
                WHERE a.id IN (
                    SELECT article_id FROM search_observations WHERE run_id = ?
                    UNION SELECT article_id FROM page_checks WHERE run_id = ?
                )
                ORDER BY a.id
                """,
                (run_id, run_id),
            ).fetchall()
    return {
        "run": dict(run),
        "articles": [dict(item) for item in articles],
        "search_observations": [dict(item) for item in search],
        "page_checks": [dict(item) for item in pages],
    }
