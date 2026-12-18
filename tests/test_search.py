from urllib.parse import parse_qs, urlsplit

from seo_testing_system.models import Article, ObservationStatus, QueryType, SearchObservation
from seo_testing_system.search.manual_capture import run_manual_capture
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url, normalize_query
from seo_testing_system.search.url_matcher import urls_match
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import (
    create_run,
    load_run_report_data,
    save_search_observation,
)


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


def test_locale_configuration_separates_language_and_country():
    from seo_testing_system.search.search_url import build_search_configuration

    config = build_search_configuration("en-US")
    assert config["hl"] == "en"
    assert config["gl"] == "us"


def test_normalize_query_preserves_google_search_operators():
    assert normalize_query('"Judul Artikel"') != normalize_query("Judul Artikel")
    assert normalize_query('“Judul   Artikel”') == normalize_query('"Judul Artikel"')
    assert normalize_query(" KEYWORD   UTAMA ") == normalize_query("keyword utama")


def test_url_matching_remains_conservative():
    assert urls_match("https://EXAMPLE.com/blog/post", "https://example.com/blog/post/")
    assert not urls_match("https://example.com/blog/Post/", "https://example.com/blog/post/")
    assert not urls_match("https://example.com/blog/post/?a=1", "https://example.com/blog/post/?a=2")


class FakePage:
    pass


class FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def wait_for_search(self, expected_query, timeout_seconds, expected_start=0):
        assert expected_query == '"Judul Artikel"'
        assert expected_start == 0
        return FakePage(), "SERP"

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
    observation = load_run_report_data(database, run_id)["search_observations"][0]
    assert (saved, paused) == (1, True)
    assert observation["status"] == ObservationStatus.FOUND.value
    assert observation["target_position"] == 1
    assert observation["confidence"] == 0.95
    assert ".png" in observation["screenshot_path"]
    assert observation["ocr_text"].startswith("Judul Artikel")
    assert observation["analysis_json"]


class FakePaginatedSession(FakeSession):
    def __init__(self):
        self.calls = 0

    def wait_for_search(self, expected_query, timeout_seconds, expected_start=0):
        self.calls += 1
        assert expected_start == (self.calls - 1) * 10
        return FakePage(), "SERP"


def test_manual_pagination_calculates_absolute_organic_position(tmp_path):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [article()], app_version="0.2.0", run_id="run-pages")
    answers = iter(["", "", "q"])
    analyses = iter([
        {"page_type": "SERP", "complete": True,
         "results": [{"title": "Other Article", "visible_url": "https://other.test/a",
                      "is_organic": True, "confidence": 0.99}]},
        {"page_type": "SERP", "complete": True,
         "results": [{"title": "Judul Artikel", "visible_url": "https://example.com/blog/post/",
                      "is_organic": True, "confidence": 0.99}]},
    ])
    saved, paused = run_manual_capture(
        str(database), run_id, input_fn=lambda _prompt: next(answers),
        output_fn=lambda _message: None, session_factory=FakePaginatedSession,
        ocr_fn=lambda _path: ("Other Article other.test a Judul Artikel example.com blog post", 0.95),
        analyzer_fn=lambda *_args, **_kwargs: next(analyses),
        evidence_dir=tmp_path / "evidence",
    )
    observation = load_run_report_data(database, run_id)["search_observations"][0]
    assert (saved, paused) == (1, True)
    assert observation["status"] == ObservationStatus.FOUND.value
    assert observation["target_position"] == 2
    assert observation["target_page"] == 2
    assert observation["pages_inspected"] == 2
    assert observation["organic_results_inspected"] == 2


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


class FakeTimeoutAfterTwoPages(FakeSession):
    def __init__(self):
        self.calls = 0

    def wait_for_search(self, expected_query, timeout_seconds, expected_start=0):
        self.calls += 1
        assert expected_start == (self.calls - 1) * 10
        if self.calls == 3:
            return None, "TIMEOUT"
        return FakePage(), "SERP"


def test_not_found_organic_count_includes_all_pages_when_next_page_times_out(tmp_path):
    database = tmp_path / "seo.db"
    initialize_database(database)
    run_id = create_run(database, [article()], app_version="0.2.0", run_id="run-timeout-pages")
    answers = iter(["", "", "", "q"])
    analyses = iter([
        {"page_type": "SERP", "complete": True, "notes": "", "results": [
            {"title": "First Other Result", "visible_url": "https://first.test/a",
             "is_organic": True, "confidence": 0.99},
            {"title": "Second Other Result", "visible_url": "https://second.test/b",
             "is_organic": True, "confidence": 0.99},
        ]},
        {"page_type": "SERP", "complete": True, "notes": "", "results": [
            {"title": "Third Other Result", "visible_url": "https://third.test/c",
             "is_organic": True, "confidence": 0.99},
            {"title": "Fourth Other Result", "visible_url": "https://fourth.test/d",
             "is_organic": True, "confidence": 0.99},
            {"title": "Fifth Other Result", "visible_url": "https://fifth.test/e",
             "is_organic": True, "confidence": 0.99},
        ]},
    ])
    ocr_text = (
        "First Other Result first.test a Second Other Result second.test b "
        "Third Other Result third.test c Fourth Other Result fourth.test d "
        "Fifth Other Result fifth.test e"
    )
    saved, paused = run_manual_capture(
        str(database), run_id, input_fn=lambda _prompt: next(answers),
        output_fn=lambda _message: None, session_factory=FakeTimeoutAfterTwoPages,
        ocr_fn=lambda _path: (ocr_text, 0.95),
        analyzer_fn=lambda *_args, **_kwargs: next(analyses),
        evidence_dir=tmp_path / "evidence",
    )
    observation = load_run_report_data(database, run_id)["search_observations"][0]
    assert (saved, paused) == (1, True)
    assert observation["status"] == ObservationStatus.NOT_FOUND_IN_SCOPE.value
    assert observation["pages_inspected"] == 2
    assert observation["organic_results_inspected"] == 5


def test_capture_does_not_resume_a_run_with_existing_blocked_observation(tmp_path):
    database = tmp_path / "blocked.db"
    initialize_database(database)
    run_id = create_run(database, [article()], app_version="0.2.0", run_id="run-blocked")
    save_search_observation(
        database,
        run_id,
        SearchObservation(
            article_id="a-1",
            query_type=QueryType.EXACT_TITLE,
            query_text='"Judul Artikel"',
            status=ObservationStatus.BLOCKED,
            notes="CAPTCHA/access denied",
        ),
    )
    messages = []

    class SessionMustNotLaunch:
        def __enter__(self):
            raise AssertionError("Guest session tidak boleh dibuka kembali setelah BLOCKED.")

    saved, paused = run_manual_capture(
        str(database),
        run_id,
        output_fn=messages.append,
        session_factory=SessionMustNotLaunch,
    )

    assert (saved, paused) == (0, True)
    assert any("sudah memiliki observasi BLOCKED" in message for message in messages)
