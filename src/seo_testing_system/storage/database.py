"""SQLite database bootstrap and additive schema migrations."""

import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS articles (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    keyword TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    locale TEXT NOT NULL DEFAULT 'id-ID',
    search_scope_pages INTEGER NOT NULL DEFAULT 10
        CHECK (search_scope_pages BETWEEN 1 AND 10),
    status TEXT NOT NULL,
    app_version TEXT NOT NULL,
    report_path TEXT
);

CREATE TABLE IF NOT EXISTS run_articles (
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES articles(id),
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    keyword TEXT NOT NULL,
    PRIMARY KEY (run_id, article_id)
);

CREATE TABLE IF NOT EXISTS search_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES articles(id),
    query_type TEXT NOT NULL,
    query_text TEXT NOT NULL,
    status TEXT NOT NULL,
    pages_inspected INTEGER NOT NULL DEFAULT 0 CHECK (pages_inspected >= 0),
    organic_results_inspected INTEGER NOT NULL DEFAULT 0
        CHECK (organic_results_inspected >= 0),
    target_position INTEGER CHECK (target_position IS NULL OR target_position >= 1),
    target_page INTEGER CHECK (target_page IS NULL OR target_page >= 1),
    matched_url TEXT,
    observed_at TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS page_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES articles(id),
    status TEXT NOT NULL,
    http_status INTEGER,
    final_url TEXT,
    page_title TEXT,
    canonical_url TEXT,
    content_detected INTEGER,
    checked_at TEXT NOT NULL,
    error TEXT,
    meta_description TEXT,
    h1_count INTEGER,
    heading_outline TEXT,
    word_count INTEGER,
    estimated_reading_minutes INTEGER,
    image_count INTEGER,
    images_broken INTEGER,
    images_missing_alt INTEGER,
    internal_link_count INTEGER,
    external_link_count INTEGER,
    keyword_occurrences INTEGER,
    findings TEXT
);

CREATE INDEX IF NOT EXISTS idx_search_observations_run
    ON search_observations(run_id, article_id);
CREATE INDEX IF NOT EXISTS idx_page_checks_run
    ON page_checks(run_id, article_id);
"""

_PAGE_CHECK_MIGRATIONS = {
    "meta_description": "TEXT",
    "h1_count": "INTEGER",
    "heading_outline": "TEXT",
    "word_count": "INTEGER",
    "estimated_reading_minutes": "INTEGER",
    "image_count": "INTEGER",
    "images_broken": "INTEGER",
    "images_missing_alt": "INTEGER",
    "internal_link_count": "INTEGER",
    "external_link_count": "INTEGER",
    "keyword_occurrences": "INTEGER",
    "findings": "TEXT",
}


def initialize_database(path: str | Path) -> None:
    """Create tables and safely add columns to databases from earlier phases."""
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)
        run_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(runs)").fetchall()
        }
        if "report_path" not in run_columns:
            connection.execute("ALTER TABLE runs ADD COLUMN report_path TEXT")
        page_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(page_checks)").fetchall()
        }
        for name, sql_type in _PAGE_CHECK_MIGRATIONS.items():
            if name not in page_columns:
                connection.execute(
                    f"ALTER TABLE page_checks ADD COLUMN {name} {sql_type}"
                )
    finally:
        connection.close()
