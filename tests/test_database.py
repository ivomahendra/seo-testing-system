import sqlite3

from seo_testing_system.storage.database import initialize_database


def test_initialize_database_creates_tables(tmp_path):
    path = tmp_path / "nested" / "test.db"
    initialize_database(path)
    with sqlite3.connect(path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
    assert {"articles", "runs", "run_articles", "search_observations", "page_checks"} <= tables
    with sqlite3.connect(path) as connection:
        run_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(runs)")
        }
    assert {
        "report_path", "search_config_json", "environment_metadata_json"
    } <= run_columns
    with sqlite3.connect(path) as connection:
        search_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(search_observations)")
        }
    assert "search_url" in search_columns


def test_initialize_database_migrates_phase_one_schema(tmp_path):
    path = tmp_path / "phase-one.db"
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE runs (
                id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                locale TEXT NOT NULL DEFAULT 'id-ID',
                search_scope_pages INTEGER NOT NULL DEFAULT 10,
                status TEXT NOT NULL,
                app_version TEXT NOT NULL
            );
            """
        )

    initialize_database(path)

    with sqlite3.connect(path) as connection:
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(runs)")
        }
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
    assert {
        "report_path", "search_config_json", "environment_metadata_json"
    } <= columns
    assert "run_articles" in tables


def test_initialize_database_adds_phase_four_columns_to_existing_page_checks(tmp_path):
    path = tmp_path / "phase-two.db"
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE runs (
                id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                locale TEXT NOT NULL DEFAULT 'id-ID',
                search_scope_pages INTEGER NOT NULL DEFAULT 10,
                status TEXT NOT NULL,
                app_version TEXT NOT NULL,
                report_path TEXT
            );
            CREATE TABLE articles (id TEXT PRIMARY KEY);
            CREATE TABLE search_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                article_id TEXT NOT NULL,
                query_type TEXT NOT NULL,
                query_text TEXT NOT NULL,
                status TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                notes TEXT
            );
            CREATE TABLE page_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL REFERENCES runs(id),
                article_id TEXT NOT NULL REFERENCES articles(id),
                status TEXT NOT NULL,
                http_status INTEGER,
                final_url TEXT,
                page_title TEXT,
                canonical_url TEXT,
                content_detected INTEGER,
                checked_at TEXT NOT NULL,
                error TEXT
            );
            """
        )

    initialize_database(path)

    with sqlite3.connect(path) as connection:
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(page_checks)")
        }
    with sqlite3.connect(path) as connection:
        search_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(search_observations)")
        }
    assert "search_url" in search_columns
    assert {
        "meta_description",
        "h1_count",
        "heading_outline",
        "word_count",
        "estimated_reading_minutes",
        "image_count",
        "images_broken",
        "images_missing_alt",
        "internal_link_count",
        "external_link_count",
        "keyword_occurrences",
        "findings",
    } <= columns
