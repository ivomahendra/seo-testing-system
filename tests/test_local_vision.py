import json
import subprocess
from types import SimpleNamespace

import pytest

from seo_testing_system.search.ocr import extract_ocr_text
from seo_testing_system.search.vision_analyzer import analyze_screenshot


def test_tesseract_adapter_returns_text_and_mean_confidence(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    image.write_bytes(b"image")
    monkeypatch.setattr("seo_testing_system.search.ocr.shutil.which", lambda _name: "/usr/bin/tesseract")
    tsv = "conf\ttext\n90\tGoogle\n70\tSearch\n"
    monkeypatch.setattr(
        "seo_testing_system.search.ocr.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=tsv, stderr=""),
    )
    text, confidence = extract_ocr_text(image)
    assert text == "Google Search"
    assert confidence == 0.8


def test_tesseract_adapter_reports_missing_binary(monkeypatch):
    monkeypatch.setattr("seo_testing_system.search.ocr.shutil.which", lambda _name: None)
    with pytest.raises(RuntimeError, match="Tesseract OCR belum terpasang"):
        extract_ocr_text("missing.png")


def test_tesseract_adapter_reports_timeout(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    image.write_bytes(b"image")
    monkeypatch.setattr("seo_testing_system.search.ocr.shutil.which", lambda _name: "/usr/bin/tesseract")

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 90)

    monkeypatch.setattr("seo_testing_system.search.ocr.subprocess.run", timeout)
    with pytest.raises(RuntimeError, match="90 detik"):
        extract_ocr_text(image)


def test_ollama_vision_client_sends_image_only_to_local_endpoint(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    image.write_bytes(b"local screenshot bytes")
    response_body = {
        "message": {"content": json.dumps({
            "page_type": "SERP", "results": [], "complete": False, "notes": ""
        })}
    }
    calls = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return json.dumps(response_body).encode("utf-8")

    def fake_urlopen(request, timeout):
        calls["url"] = request.full_url
        calls["timeout"] = timeout
        calls["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse()

    monkeypatch.setattr(
        "seo_testing_system.search.vision_analyzer.urllib.request.urlopen", fake_urlopen
    )
    result = analyze_screenshot(image, "OCR text", model="qwen3-vl:4b")
    assert result["page_type"] == "SERP"
    assert calls["url"] == "http://127.0.0.1:11434/api/chat"
    assert calls["payload"]["model"] == "qwen3-vl:4b"
    assert calls["payload"]["messages"][1]["images"]
    assert calls["timeout"] == 600
