import pytest

from seo_testing_system.models import (
    Article,
    ObservationStatus,
    QueryType,
    SearchObservation,
)
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import (
    create_run,
    load_run_report_data,
    save_page_check,
    save_search_observation,
)
from seo_testing_system.workflow import run_workflow


def _article():
    return Article("article-1", "Judul", "https://example.com/post/", "keyword")


def _save_all_search_observations(database, run_id):
    for query_type in QueryType:
        save_search_observation(
            database,
            run_id,
            SearchObservation(
                article_id="article-1",
                query_type=query_type,
                query_text=query_type.value,
                status=ObservationStatus.NOT_FOUND_IN_SCOPE,
            ),
        )


def test_workflow_pause_keeps_run_open_and_writes_interim_report(tmp_path, monkeypatch):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [_article()], app_version="0.1.0", run_id="run-pause")
    save_search_observation(
        database,
        run_id,
        SearchObservation(
            article_id="article-1",
            query_type=QueryType.EXACT_TITLE,
            query_text='"Judul"',
            status=ObservationStatus.BLOCKED,
        ),
    )
    monkeypatch.setattr(
        "seo_testing_system.workflow.run_manual_capture", lambda *args, **kwargs: (0, True)
    )
    monkeypatch.setattr(
        "seo_testing_system.workflow.run_page_qa",
        lambda *args, **kwargs: pytest.fail("Page QA tidak boleh berjalan saat SERP dijeda."),
    )

    result = run_workflow(database, run_id, report_path=tmp_path / "interim.txt")
    data = load_run_report_data(database, run_id)

    assert result["status"] == "PAUSED"
    assert result["search_completed"] == 1
    assert result["search_expected"] == 3
    assert data["run"]["status"] == "RUNNING"
    assert (tmp_path / "interim.txt").exists()


def test_workflow_completes_and_generates_final_report(tmp_path, monkeypatch):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [_article()], app_version="0.1.0", run_id="run-done")
    _save_all_search_observations(database, run_id)
    monkeypatch.setattr(
        "seo_testing_system.workflow.run_manual_capture", lambda *args, **kwargs: (0, False)
    )

    def fake_page_qa(path, current_run_id, **kwargs):
        save_page_check(
            path,
            current_run_id,
            "article-1",
            status="PASS",
            http_status=200,
            content_detected=True,
        )
        return 1, 0

    monkeypatch.setattr("seo_testing_system.workflow.run_page_qa", fake_page_qa)
    report = tmp_path / "final.txt"
    result = run_workflow(database, run_id, report_path=report)
    data = load_run_report_data(database, run_id)

    assert result["status"] == "COMPLETED"
    assert result["search_completed"] == result["search_expected"] == 3
    assert result["page_saved"] == 1
    assert data["run"]["status"] == "COMPLETED"
    assert data["run"]["report_path"] == str(report)
    assert "Status       : COMPLETED" in report.read_text(encoding="utf-8")


def test_workflow_rejects_a_run_that_is_already_completed(tmp_path):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [_article()], app_version="0.1.0", run_id="run-old")
    from seo_testing_system.storage.repository import finish_run

    finish_run(database, run_id)
    with pytest.raises(ValueError, match="RUNNING"):
        run_workflow(database, run_id)
