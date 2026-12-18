"""Isolated Chromium Guest session for user-initiated Google SERP observation."""

import tempfile
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from seo_testing_system.search.search_url import normalize_query


class GuestSerpSession:
    """Launch a disposable Chromium Guest window; never navigate to a Google query."""

    def __init__(self, *, headless: bool = False, poll_seconds: float = 0.5):
        self.headless = headless
        self.poll_seconds = poll_seconds
        self._temporary_profile = None
        self._playwright = None
        self._context = None

    def __enter__(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                'Playwright belum terpasang. Jalankan: pip install -e ".[browser]" '
                "dan playwright install chromium."
            ) from exc
        self._temporary_profile = tempfile.TemporaryDirectory(prefix="seo-guest-")
        try:
            self._playwright = sync_playwright().start()
            self._context = self._playwright.chromium.launch_persistent_context(
                user_data_dir=self._temporary_profile.name, headless=self.headless,
                args=["--guest", "--no-first-run", "--disable-sync"],
                viewport={"width": 1365, "height": 900},
                locale="id-ID", timezone_id="Asia/Jakarta",
            )
            if not self._context.pages:
                self._context.new_page()
            self._context.pages[0].goto("about:blank")
            return self
        except Exception as exc:
            self._cleanup()
            raise RuntimeError(f"Gagal membuka Chromium Guest: {exc}") from exc

    def wait_for_search(self, expected_query: str, timeout_seconds: int = 600,
                        expected_start: int = 0):
        """Wait for a manually opened Google SERP at the requested result-page offset."""
        deadline = time.monotonic() + timeout_seconds
        expected = normalize_query(expected_query)
        while time.monotonic() < deadline:
            for page in list(self._context.pages):
                url = urlsplit(page.url)
                host = (url.hostname or "").lower()
                is_google = (
                    host == "google.com"
                    or host.endswith(".google.com")
                    or host == "google.co.id"
                    or host.endswith(".google.co.id")
                )
                if is_google:
                    if url.path.startswith("/sorry"):
                        return page, "BLOCKED"
                    if url.path == "/search":
                        params = parse_qs(url.query)
                        actual = normalize_query(params.get("q", [""])[0])
                        try:
                            start = int(params.get("start", ["0"])[0])
                        except ValueError:
                            start = -1
                        if actual == expected and start == expected_start:
                            try:
                                page.wait_for_load_state("domcontentloaded", timeout=5000)
                            except Exception:
                                pass
                            try:
                                page.wait_for_timeout(1500)
                            except Exception:
                                continue
                            return page, "SERP"
            time.sleep(self.poll_seconds)
        return None, "TIMEOUT"

    def screenshot(self, page, destination: str | Path) -> Path:
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            page.screenshot(path=str(path), full_page=True, animations="disabled")
        except Exception as exc:
            raise RuntimeError(f"Gagal mengambil screenshot SERP: {exc}") from exc
        return path

    def _cleanup(self):
        try:
            if self._context is not None:
                self._context.close()
        except Exception:
            pass
        try:
            if self._playwright is not None:
                self._playwright.stop()
        except Exception:
            pass
        finally:
            if self._temporary_profile is not None:
                self._temporary_profile.cleanup()
        self._context = self._playwright = self._temporary_profile = None

    def __exit__(self, exc_type, exc, traceback):
        self._cleanup()
