from urllib.parse import parse_qs, urlsplit

from seo_testing_system.models import Article, ObservationStatus, QueryType
from seo_testing_system.search.manual_capture import run_manual_capture
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url
from seo_testing_system.search.url_matcher import urls_match
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import create_run, finish_run, load_run_report_data


def article():
    return Article(
        "a-1", "Judul Artikel", "https://Example.com/blog/post/", "keyword utama"
    )


def test_builds_three_queries_in_agreed_order():
    queries = build_article_queries(
        {
            "title": "Judul Artikel",
            "url": "https://example.com/blog/post/",
            "keyword": "keyword utama",
        }
    )
    assert queries == [
        (QueryType.EXACT_TITLE, '"Judul Artikel"'),
        (QueryType.URL_DIAGNOSTIC, "site:example.com/blog/post/"),
        (QueryType.PRIMARY_KEYWORD, "keyword utama"),
    ]


def test_google_url_uses_indonesia_locale():
    parsed = urlsplit(build_google_search_url('"Judul"'))
    params = parse_qs(parsed.query)
    assert parsed.netloc == "www.google.co.id"
    assert params["hl"] == ["id"]
    assert params["gl"] == ["id"]
    assert params["num"] == ["10"]
    assert params["q"] == ['"Judul"']


def test_url_matching_is_conservative():
    assert urls_match("https://EXAMPLE.com/blog/post", "https://example.com/blog/post/")
    assert not urls_match("https://example.com/blog/Post/", "https://example.com/blog/post/")
    assert not urls_match(
        "https://example.com/blog/post/?a=1", "https://example.com/blog/post/?a=2"
    )
    assert not urls_match("https://example.com/blog/post/", "https://other.com/blog/post/")


def test_manual_capture_saves_each_observation_and_can_resume(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    answers = iter(["f", "1", "1", "5", "10", "https://example.com/blog/post/", "", "q"])
    output = []

    saved, stopped = run_manual_capture(
        str(db),
        run_id,
        open_browser=False,
        input_fn=lambda _prompt: next(answers),
        output_fn=output.append,
    )
    data = load_run_report_data(db, run_id)
    assert (saved, stopped) == (1, True)
    assert len(data["search_observations"]) == 1
    assert data["search_observations"][0]["status"] == ObservationStatus.FOUND.value
    assert data["search_observations"][0]["target_position"] == 5
    assert data["search_observations"][0]["search_url"].startswith(
        "https://www.google.co.id/search?"
    )


def test_different_candidate_url_is_not_counted_as_found(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    answers = iter(["f", "1", "1", "5", "10", "https://example.com/another-post/", "", "q"])

    saved, stopped = run_manual_capture(
        str(db),
        run_id,
        open_browser=False,
        input_fn=lambda _prompt: next(answers),
        output_fn=lambda _message: None,
    )
    observation = load_run_report_data(db, run_id)["search_observations"][0]
    assert (saved, stopped) == (1, True)
    assert observation["status"] == ObservationStatus.INCONCLUSIVE.value
    assert observation["target_position"] is None
    assert "URL kandidat" in observation["notes"]


def test_invalid_candidate_url_is_saved_as_inconclusive(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    answers = iter(["f", "1", "1", "5", "10", "1", "", "q"])

    saved, stopped = run_manual_capture(
        str(db),
        run_id,
        open_browser=False,
        input_fn=lambda _prompt: next(answers),
        output_fn=lambda _message: None,
    )
    observation = load_run_report_data(db, run_id)["search_observations"][0]
    assert (saved, stopped) == (1, True)
    assert observation["status"] == ObservationStatus.INCONCLUSIVE.value
    assert "tidak valid" in observation["notes"]


def test_quit_at_numeric_prompt_pauses_without_losing_run(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    answers = iter(["f", "q"])

    saved, stopped = run_manual_capture(
        str(db),
        run_id,
        open_browser=False,
        input_fn=lambda _prompt: next(answers),
        output_fn=lambda _message: None,
    )
    assert (saved, stopped) == (0, True)
    assert load_run_report_data(db, run_id)["search_observations"] == []


def test_serp_delay_is_applied_once_per_opened_query(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    delays = []
    answers = iter(["q"])
    output = []

    saved, stopped = run_manual_capture(
        str(db),
        run_id,
        open_browser=False,
        delay_seconds=30,
        input_fn=lambda _prompt: next(answers),
        output_fn=output.append,
        sleep_fn=delays.append,
    )
    assert (saved, stopped) == (0, True)
    assert delays == [30]
    assert any("query 1/3" in line for line in output)
    assert any("30 detik" in line for line in output)


def test_manual_capture_rejects_invalid_delay(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    try:
        run_manual_capture(str(db), run_id, delay_seconds=-1, open_browser=False)
    except ValueError as exc:
        assert "delay_seconds" in str(exc)
    else:
        raise AssertionError("Negative delay should be rejected")


def test_manual_capture_rejects_completed_run(tmp_path):
    db = tmp_path / "seo.db"
    initialize_database(db)
    run_id = create_run(db, [article()], app_version="0.1.0", run_id="run-1")
    finish_run(db, run_id)
    try:
        run_manual_capture(str(db), run_id, open_browser=False)
    except ValueError as exc:
        assert "RUNNING" in str(exc)
    else:
        raise AssertionError("Completed run should not accept new search observations")
