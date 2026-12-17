from seo_testing_system.models import Article
from seo_testing_system.reporting.txt_report import write_run_report
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import create_run, finish_run


def test_report_includes_run_metadata_and_articles(tmp_path):
    db = tmp_path / "seo.db"
    output = tmp_path / "reports" / "run-1.txt"
    initialize_database(db)
    run_id = create_run(
        db,
        [Article("a-1", "Artikel contoh", "https://example.com/a/", "contoh")],
        app_version="0.1.0",
        run_id="run-1",
    )
    finish_run(db, run_id, report_path=str(output))

    result = write_run_report(db, run_id, output)

    report = result.read_text(encoding="utf-8")
    assert "SEO TESTING SYSTEM" in report
    assert "run-1" in report
    assert "Artikel contoh" in report
    assert "Belum ada observasi pencarian" in report
    assert "NOT_FOUND_IN_SCOPE tidak berarti NOT_INDEXED" in report
