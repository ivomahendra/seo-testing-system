"""Real Chromium and local OCR smoke test for the disposable browser lifecycle."""

from pathlib import Path

import pytest

from seo_testing_system.browser.guest_session import GuestSerpSession
from seo_testing_system.search.ocr import extract_ocr_text


def test_chromium_screenshot_and_tesseract_work_end_to_end(tmp_path):
    pytest.importorskip("playwright")
    session = GuestSerpSession(headless=True)
    screenshot = tmp_path / "browser-smoke.png"
    with session as guest:
        profile = guest._temporary_profile.name
        assert guest._context.pages
        page = guest._context.pages[0]
        assert page.url == "about:blank"
        page.set_content(
            "<html><body style='margin:40px'><h1 style='font-size:64px'>SEO TEST 123</h1>"
            "</body></html>"
        )
        guest.screenshot(page, screenshot)
        assert screenshot.is_file() and screenshot.stat().st_size > 0
    assert guest._context is None
    assert guest._temporary_profile is None
    assert not Path(profile).exists()

    recognized, confidence = extract_ocr_text(screenshot)
    normalized = "".join(character for character in recognized.casefold() if character.isalnum())
    assert "seotest123" in normalized
    assert confidence > 0.5
