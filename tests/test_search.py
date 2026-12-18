from urllib.parse import parse_qs, urlsplit

from seo_testing_system.models import Article, ObservationStatus, QueryType
from seo_testing_system.search.manual_capture import run_manual_capture
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url, normalize_query
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import create_run, load_run_report_data


def article():
    return Article("a-1", "Judul Artikel", "https://example.com/blog/post/", "keyword utama")


def test_builds_three_queries_in_agreed_order():
    queries = build_article_queries({"title": "Judul Artikel",
        "url": "https://example.com/blog/post/", "keyword": "keyword utama"})
    assert queries == [
        (QueryType.EXACT_TITLE, '"Judul Artikel"'),
        (QueryType.URL_DIAGNOSTIC, "site:example.com/blog/post/"),
        (QueryType.PRIMARY_KEYWORD, "keyword utama"),
    ]


def test_google_url_uses_indonesia_locale():
    parsed = urlsplit(build_google_search_url('"Judul"'))
    params = parse_qs(parsed.query)
    assert parsed.netloc == "www.google.co.id"
    assert params["hl"] == ["id"] and params["gl"] == ["id"]
    assert params["num"] == ["10"] and params["q"] == ['"Judul"']


def test_normalize_query_ignores_google_quote_encoding():
    assert normalize_query('"Judul Artikel"') == normalize_query("Judul Artikel")


class FakePage:
    pass


class FakeSession:
    def __init__(self):
        self.page = FakePage()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def wait_for_search(self, expected_query, timeout_seconds):
        assert expected_query == '"Judul Artikel"'
        return self.page, "SERP"

    def screenshot(self, page, destination):
        from pathlib import Path
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture screenshot")
        return path


def test_guest_capture_saves_screenshot_ocr_and_vlm_evidence(tmp_path):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [article()], app_version="0.2.0", run_id="run-guest")
    answers = iter(["", "q"])
    analysis = {
        "page_type": "SERP", "complete": True, "notes": "",
        "results": [{
            "title": "Judul Artikel", "visible_url": "https://example.com/blog/post/",
            "is_organic": True, "confidence": 0.98,
        }],
    }
    saved, paused = run_manual_capture(
        str(database), run_id, input_fn=lambda _prompt: next(answers),
        output_fn=lambda _message: None, session_factory=FakeSession,
        ocr_fn=lambda _path: ("Judul Artikel https://example.com/blog/post/", 0.95),
        analyzer_fn=lambda *_args, **_kwargs: analysis,
        evidence_dir=tmp_path / "evidence",
    )
    data = load_run_report_data(database, run_id)
    observation = data["search_observations"][0]
    assert (saved, paused) == (1, True)
    assert observation["status"] == ObservationStatus.FOUND.value
    assert observation["target_position"] == 1
    assert observation["confidence"] == 0.95
    assert observation["screenshot_path"].endswith(".png")
    assert observation["ocr_text"].startswith("Judul Artikel")
    assert observation["analysis_json"]


def test_capture_rejects_invalid_timeout(tmp_path):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [article()], app_version="0.2.0")
    try:
        run_manual_capture(str(database), run_id, browser_timeout_seconds=1)
    except ValueError as exc:
        assert "browser_timeout_seconds" in str(exc)
    else:
        raise AssertionError("Timeout below 30 seconds must be rejected")
