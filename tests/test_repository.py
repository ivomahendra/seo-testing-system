import sqlite3

import pytest

from seo_testing_system.models import Article, ObservationStatus, QueryType, SearchObservation
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import (
    create_run,
    finish_run,
    load_run_report_data,
    save_page_check,
    save_search_observation,
    set_report_path,
)


def sample_article():
    return Article("article-1", "Judul artikel", "https://example.com/post/", "keyword")


def test_create_run_persists_article_snapshot(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [sample_article()], app_version="0.1.0", run_id="run-1")
    data = load_run_report_data(db, run_id)
    assert data["run"]["status"] == "RUNNING"
    assert data["articles"][0]["id"] == "article-1"
    assert '"google_domain"' in data["run"]["search_config_json"]
    assert '"python_version"' in data["run"]["environment_metadata_json"]


def test_save_observations_and_finish_run(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [sample_article()], app_version="0.1.0")
    observation = SearchObservation(
        article_id="article-1",
        query_type=QueryType.PRIMARY_KEYWORD,
        query_text="keyword",
        status=ObservationStatus.FOUND,
        pages_inspected=2,
        organic_results_inspected=18,
        target_position=7,
        target_page=1,
        matched_url="https://example.com/post/",
        search_url="https://www.google.co.id/search?q=keyword&hl=id&gl=id&num=10",
    )
    save_search_observation(db, run_id, observation, notes="observasi uji")
    save_page_check(
        db,
        run_id,
        "article-1",
        status="PASS",
        http_status=200,
        final_url="https://example.com/post/",
        page_title="Judul artikel",
        content_detected=True,
    )
    finish_run(db, run_id, report_path="reports/test.txt")
    data = load_run_report_data(db, run_id)
    assert data["run"]["status"] == "COMPLETED"
    assert data["run"]["report_path"] == "reports/test.txt"
    assert data["search_observations"][0]["target_position"] == 7
    assert data["search_observations"][0]["search_url"].startswith(
        "https://www.google.co.id/search?"
    )
    assert data["page_checks"][0]["content_detected"] == 1


def test_create_run_rejects_invalid_scope(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    with pytest.raises(ValueError, match="di antara 1 dan 10"):
        create_run(db, [sample_article()], app_version="0.1.0", search_scope_pages=11)


def test_foreign_keys_are_enforced(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    with pytest.raises(sqlite3.IntegrityError):
        save_page_check(db, "missing-run", "missing-article", status="PASS")


def test_run_article_metadata_is_an_immutable_snapshot(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    original = sample_article()
    run_id = create_run(db, [original], app_version="0.1.0")
    changed = Article("article-1", "Judul diperbarui", "https://example.com/new/", "keyword baru")
    create_run(db, [changed], app_version="0.1.0")

    data = load_run_report_data(db, run_id)
    assert data["articles"][0]["title"] == "Judul artikel"
    assert data["articles"][0]["url"] == "https://example.com/post/"


def test_set_report_path_does_not_complete_run(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [sample_article()], app_version="0.1.0")
    set_report_path(db, run_id, "reports/interim.txt")

    data = load_run_report_data(db, run_id)
    assert data["run"]["status"] == "RUNNING"
    assert data["run"]["report_path"] == "reports/interim.txt"


def test_search_observation_requires_article_in_run_snapshot(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    create_run(db, [sample_article()], app_version="0.1.0", run_id="run-1")
    other = Article("article-2", "Artikel lain", "https://example.com/other/", "lain")
    create_run(db, [other], app_version="0.1.0", run_id="run-2")
    observation = SearchObservation(
        article_id="article-2",
        query_type=QueryType.PRIMARY_KEYWORD,
        query_text="lain",
        status=ObservationStatus.NOT_FOUND_IN_SCOPE,
    )

    with pytest.raises(ValueError, match="tidak termasuk dalam run"):
        save_search_observation(db, "run-1", observation)


def test_page_check_requires_article_in_run_snapshot(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    create_run(db, [sample_article()], app_version="0.1.0", run_id="run-1")
    other = Article("article-2", "Artikel lain", "https://example.com/other/", "lain")
    create_run(db, [other], app_version="0.1.0", run_id="run-2")

    with pytest.raises(ValueError, match="tidak termasuk dalam run"):
        save_page_check(db, "run-1", "article-2", status="PASS")


def test_save_page_check_persists_article_analysis_metrics(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [sample_article()], app_version="0.1.0")
    save_page_check(
        db,
        run_id,
        "article-1",
        status="PASS",
        http_status=200,
        page_title="Judul artikel",
        meta_description="Deskripsi artikel",
        h1_count=1,
        heading_outline='["h1: Judul artikel", "h2: Isi"]',
        word_count=1250,
        estimated_reading_minutes=7,
        image_count=3,
        images_broken=1,
        images_missing_alt=2,
        internal_link_count=4,
        external_link_count=2,
        keyword_occurrences=8,
        findings='["BROKEN_IMAGES", "IMAGES_WITHOUT_ALT"]',
    )

    data = load_run_report_data(db, run_id)
    page = data["page_checks"][0]
    assert page["word_count"] == 1250
    assert page["estimated_reading_minutes"] == 7
    assert page["images_broken"] == 1
    assert page["images_missing_alt"] == 2
    assert page["keyword_occurrences"] == 8
