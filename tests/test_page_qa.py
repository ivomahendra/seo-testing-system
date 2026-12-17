from seo_testing_system.browser.page_qa import _SNAPSHOT_SCRIPT


def test_snapshot_script_extracts_article_metadata_and_content_signals():
    assert "document.querySelector('article')" in _SNAPSHOT_SCRIPT
    assert 'meta[name="description"]' in _SNAPSHOT_SCRIPT
    assert 'link[rel="canonical"]' in _SNAPSHOT_SCRIPT
    assert "querySelectorAll('img')" in _SNAPSHOT_SCRIPT
    assert "querySelectorAll('a[href]')" in _SNAPSHOT_SCRIPT


def test_page_qa_skips_articles_with_saved_results_without_launching_browser(tmp_path):
    from seo_testing_system.browser.page_qa import run_page_qa
    from seo_testing_system.models import Article
    from seo_testing_system.storage.database import initialize_database
    from seo_testing_system.storage.repository import create_run, save_page_check

    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(
        database,
        [Article("article-1", "Judul", "https://example.com/post/", "keyword")],
        app_version="0.1.0",
    )
    save_page_check(database, run_id, "article-1", status="PASS", http_status=200)

    assert run_page_qa(str(database), run_id) == (0, 0)
