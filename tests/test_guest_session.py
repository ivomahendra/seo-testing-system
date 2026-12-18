import sys
import types
from pathlib import Path
from types import SimpleNamespace

from seo_testing_system.browser.guest_session import GuestSerpSession


class FakePage:
    def __init__(self, url="about:blank"):
        self.url = url
        self.visited = None

    def goto(self, url):
        self.visited = url

    def wait_for_load_state(self, state=None, **kwargs):
        return None

    def wait_for_timeout(self, milliseconds):
        return None


class FakeContext:
    def __init__(self):
        self.pages = [FakePage()]
        self.closed = False

    def close(self):
        self.closed = True


def test_guest_session_uses_temporary_profile_and_cleans_it(monkeypatch):
    context = FakeContext()
    calls = {}

    class FakeBrowserType:
        def launch_persistent_context(self, **kwargs):
            calls.update(kwargs)
            return context

    class FakePlaywright:
        chromium = FakeBrowserType()
        stopped = False

        def stop(self):
            self.stopped = True

    playwright = FakePlaywright()

    class Starter:
        def start(self):
            return playwright

    package = types.ModuleType("playwright")
    sync_api = types.ModuleType("playwright.sync_api")
    sync_api.sync_playwright = lambda: Starter()
    monkeypatch.setitem(sys.modules, "playwright", package)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", sync_api)

    with GuestSerpSession() as session:
        profile = Path(session._temporary_profile.name)
        assert profile.exists()
        assert "--guest" in calls["args"]
        assert calls["headless"] is False
        assert context.pages[0].visited == "about:blank"

    assert not profile.exists()
    assert context.closed
    assert playwright.stopped


def test_guest_session_matches_expected_query_and_page_offset():
    page = FakePage("https://www.google.co.id/search?q=keyword+utama&start=10")
    session = GuestSerpSession(poll_seconds=0.001)
    session._context = SimpleNamespace(pages=[page])
    found_page, state = session.wait_for_search(
        "keyword utama", timeout_seconds=1, expected_start=10
    )
    assert found_page is page
    assert state == "SERP"


def test_guest_session_does_not_accept_lookalike_google_domains():
    page = FakePage("https://notgoogle.com/search?q=keyword")
    session = GuestSerpSession(poll_seconds=0.001)
    session._context = SimpleNamespace(pages=[page])
    found_page, state = session.wait_for_search("keyword", timeout_seconds=0.01)
    assert found_page is None
    assert state == "TIMEOUT"


def test_guest_session_rejects_different_query_without_waiting():
    page = FakePage("https://www.google.co.id/search?q=other")
    session = GuestSerpSession()
    session._context = SimpleNamespace(pages=[page])
    found_page, state = session.wait_for_search("expected query", timeout_seconds=0)
    assert found_page is None
    assert state == "TIMEOUT"


def test_guest_session_does_not_accept_unquoted_exact_title_query():
    page = FakePage("https://www.google.co.id/search?q=Judul+Artikel")
    session = GuestSerpSession(poll_seconds=0.001)
    session._context = SimpleNamespace(pages=[page])
    found_page, state = session.wait_for_search(
        '"Judul Artikel"', timeout_seconds=0.01
    )
    assert found_page is None
    assert state == "TIMEOUT"
