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
    assert {"articles", "runs", "search_observations", "page_checks"} <= tables
