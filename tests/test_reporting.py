from seo_testing_system.models import Article
from seo_testing_system.reporting.txt_report import write_run_report
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import create_run, load_run_report_data, save_page_check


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
    result = write_run_report(db, run_id, output)
    data = load_run_report_data(db, run_id)

    report = result.read_text(encoding="utf-8")
    assert "SEO TESTING SYSTEM" in report
    assert "run-1" in report
    assert data["run"]["status"] == "RUNNING"
    assert data["run"]["report_path"] is None
    assert "Artikel contoh" in report
    assert "Belum ada observasi pencarian" in report
    assert "NOT_FOUND_IN_SCOPE tidak berarti NOT_INDEXED" in report
    assert "Google domain : https://www.google.co.id" in report
    assert "Python        :" in report



def test_report_summarizes_latest_page_qa_attempt_but_preserves_history(tmp_path):
    db = tmp_path / "seo.db"
    output = tmp_path / "reports" / "retry.txt"
    initialize_database(db)
    run_id = create_run(
        db,
        [Article("a-1", "Artikel contoh", "https://example.com/a/", "contoh")],
        app_version="0.1.0",
        run_id="run-retry",
    )
    save_page_check(db, run_id, "a-1", status="PAGE_ERROR", error="temporary failure")
    save_page_check(db, run_id, "a-1", status="PASS", http_status=200, content_detected=True)

    write_run_report(db, run_id, output)
    report = output.read_text(encoding="utf-8")

    assert "Artikel belum diperiksa page QA: 0" in report
    assert "PAGE QA terbaru PASS: 1" in report
    assert "PAGE QA terbaru PAGE_ERROR: 0" in report
    assert "Total percobaan Page QA (termasuk riwayat): 2" in report
    assert "temporary failure" in report
