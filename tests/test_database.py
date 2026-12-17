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
    assert "report_path" in run_columns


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
    assert "report_path" in columns
    assert "run_articles" in tables
