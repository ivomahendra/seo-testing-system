"""Real Chromium smoke test for the disposable Guest browser lifecycle."""

import pytest

from seo_testing_system.browser.guest_session import GuestSerpSession


def test_chromium_guest_session_starts_and_cleans_temporary_profile():
    pytest.importorskip("playwright")
    session = GuestSerpSession(headless=True)
    with session as guest:
        profile = guest._temporary_profile.name
        assert guest._context.pages
        page = guest._context.pages[0]
        assert page.url == "about:blank"
        assert page.evaluate("1 + 1") == 2
    assert guest._context is None
    assert guest._temporary_profile is None
    from pathlib import Path
    assert not Path(profile).exists()
