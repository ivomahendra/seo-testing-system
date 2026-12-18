"""SQLite database bootstrap and additive schema migrations."""

import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS articles (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL, keyword TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY, started_at TEXT NOT NULL, completed_at TEXT,
    locale TEXT NOT NULL DEFAULT 'id-ID',
    search_scope_pages INTEGER NOT NULL DEFAULT 10
        CHECK (search_scope_pages BETWEEN 1 AND 10),
    status TEXT NOT NULL, app_version TEXT NOT NULL, report_path TEXT,
    search_config_json TEXT, environment_metadata_json TEXT
);
CREATE TABLE IF NOT EXISTS run_articles (
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES articles(id),
    title TEXT NOT NULL, url TEXT NOT NULL, keyword TEXT NOT NULL,
    PRIMARY KEY (run_id, article_id)
);
CREATE TABLE IF NOT EXISTS search_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES articles(id),
    query_type TEXT NOT NULL, query_text TEXT NOT NULL, search_url TEXT,
    status TEXT NOT NULL,
    pages_inspected INTEGER NOT NULL DEFAULT 0 CHECK (pages_inspected >= 0),
    organic_results_inspected INTEGER NOT NULL DEFAULT 0
        CHECK (organic_results_inspected >= 0),
    target_position INTEGER CHECK (target_position IS NULL OR target_position >= 1),
    target_page INTEGER CHECK (target_page IS NULL OR target_page >= 1),
    matched_url TEXT, observed_at TEXT NOT NULL, notes TEXT,
    screenshot_path TEXT, confidence REAL, ocr_text TEXT, analysis_json TEXT
);
CREATE TABLE IF NOT EXISTS page_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES articles(id),
    status TEXT NOT NULL, http_status INTEGER, final_url TEXT, page_title TEXT,
    canonical_url TEXT, content_detected INTEGER, checked_at TEXT NOT NULL, error TEXT,
    meta_description TEXT, h1_count INTEGER, heading_outline TEXT, word_count INTEGER,
    estimated_reading_minutes INTEGER, image_count INTEGER, images_broken INTEGER,
    images_missing_alt INTEGER, internal_link_count INTEGER, external_link_count INTEGER,
    keyword_occurrences INTEGER, findings TEXT
);
CREATE INDEX IF NOT EXISTS idx_search_observations_run
    ON search_observations(run_id, article_id);
CREATE INDEX IF NOT EXISTS idx_page_checks_run ON page_checks(run_id, article_id);
"""

_RUN_MIGRATIONS = {
    "report_path": "TEXT", "search_config_json": "TEXT", "environment_metadata_json": "TEXT",
}
_SEARCH_MIGRATIONS = {
    "search_url": "TEXT", "screenshot_path": "TEXT", "confidence": "REAL",
    "ocr_text": "TEXT", "analysis_json": "TEXT",
}
_PAGE_CHECK_MIGRATIONS = {
    "meta_description": "TEXT", "h1_count": "INTEGER", "heading_outline": "TEXT",
    "word_count": "INTEGER", "estimated_reading_minutes": "INTEGER",
    "image_count": "INTEGER", "images_broken": "INTEGER",
    "images_missing_alt": "INTEGER", "internal_link_count": "INTEGER",
    "external_link_count": "INTEGER", "keyword_occurrences": "INTEGER", "findings": "TEXT",
}


def _add_missing_columns(connection: sqlite3.Connection, table: str, migrations: dict[str, str]) -> None:
    columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, sql_type in migrations.items():
        if name not in columns:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}")


def initialize_database(path: str | Path) -> None:
    """Create tables and safely add columns to databases from earlier phases."""
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)
        _add_missing_columns(connection, "runs", _RUN_MIGRATIONS)
        _add_missing_columns(connection, "search_observations", _SEARCH_MIGRATIONS)
        _add_missing_columns(connection, "page_checks", _PAGE_CHECK_MIGRATIONS)
        connection.commit()
    finally:
        connection.close()
