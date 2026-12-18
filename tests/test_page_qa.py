from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from seo_testing_system.browser.page_qa import _SNAPSHOT_SCRIPT


def test_snapshot_script_extracts_article_metadata_and_content_signals():
    assert "document.querySelector('article')" in _SNAPSHOT_SCRIPT
    assert 'meta[name="description"]' in _SNAPSHOT_SCRIPT
    assert 'link[rel="canonical"]' in _SNAPSHOT_SCRIPT
    assert "querySelectorAll('img')" in _SNAPSHOT_SCRIPT
    assert "querySelectorAll('a[href]')" in _SNAPSHOT_SCRIPT
    assert "document.readyState" in _SNAPSHOT_SCRIPT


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


@pytest.fixture
def local_article_server():
    class ArticleHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"""<!doctype html>
<html lang="id">
<head>
  <title>Artikel Fixture</title>
  <meta name="description" content="Fixture untuk pengujian page QA">
  <link rel="canonical" href="/article">
  <script>throw new Error("fixture runtime failure")</script>
</head>
<body>
  <main><article>
    <h1>Keyword Fixture</h1>
    <p>Konten artikel fixture untuk menguji browser dan pemeriksaan halaman.</p>
  </article></main>
</body>
</html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, _format, *_args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), ArticleHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/article"
    server.shutdown()
    thread.join()
    server.server_close()


def test_page_qa_browser_integration_records_runtime_and_document_signals(
    tmp_path, local_article_server
):
    pytest.importorskip("playwright.sync_api")
    from seo_testing_system.browser.page_qa import run_page_qa
    from seo_testing_system.models import Article
    from seo_testing_system.storage.database import initialize_database
    from seo_testing_system.storage.repository import create_run, load_run_report_data

    database = tmp_path / "browser-integration.db"
    initialize_database(database)
    run_id = create_run(
        database,
        [
            Article(
                "fixture-article",
                "Artikel Fixture",
                local_article_server,
                "Keyword Fixture",
            )
        ],
        app_version="0.1.0",
    )

    assert run_page_qa(str(database), run_id, timeout_ms=5_000) == (1, 0)

    page_check = load_run_report_data(database, run_id)["page_checks"][0]
    findings = page_check["findings"]
    assert page_check["status"] == "PASS"
    assert "DOCUMENT_LOAD_COMPLETE" in findings
    assert "DESKTOP_VIEWPORT_1365X900" in findings
    assert "RUNTIME_PAGE_ERROR: fixture runtime failure" in findings


def test_page_qa_completion_uses_latest_attempt_and_retries_page_errors(tmp_path):
    from seo_testing_system.models import Article
    from seo_testing_system.storage.database import initialize_database
    from seo_testing_system.storage.repository import (
        create_run,
        load_page_completed_article_ids,
        save_page_check,
    )

    database = tmp_path / "page-retry.db"
    initialize_database(database)
    run_id = create_run(
        database,
        [Article("article-1", "Judul", "https://example.com/post/", "keyword")],
        app_version="0.1.0",
    )

    save_page_check(database, run_id, "article-1", status="PAGE_ERROR", error="temporary failure")
    assert load_page_completed_article_ids(database, run_id) == set()

    save_page_check(database, run_id, "article-1", status="PASS", http_status=200)
    assert load_page_completed_article_ids(database, run_id) == {"article-1"}

    save_page_check(database, run_id, "article-1", status="PAGE_ERROR", error="later failure")
    assert load_page_completed_article_ids(database, run_id) == set()
