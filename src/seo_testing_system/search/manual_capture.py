"""Screenshot-based SERP observation in a disposable Chromium Guest session."""

import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Callable

from seo_testing_system.browser.guest_session import GuestSerpSession
from seo_testing_system.models import QueryType, SearchObservation
from seo_testing_system.search.ocr import extract_ocr_text
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url
from seo_testing_system.search.vision_analyzer import analyze_screenshot, evaluate_serp_analysis
from seo_testing_system.storage.repository import load_run_report_data, save_search_observation

LOGGER = logging.getLogger(__name__)
Input = Callable[[str], str]
Output = Callable[[str], None]


def _safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_")[:80] or "item"


def run_manual_capture(
    database_path: str,
    run_id: str,
    *,
    browser_timeout_seconds: int = 600,
    model: str = "qwen3-vl:4b",
    ollama_url: str = "http://127.0.0.1:11434",
    evidence_dir: str | Path = "data/evidence",
    input_fn: Input = input,
    output_fn: Output = print,
    session_factory=GuestSerpSession,
    ocr_fn=extract_ocr_text,
    analyzer_fn=analyze_screenshot,
) -> tuple[int, bool]:
    """Observe pending queries; Google searches are always initiated manually by the user."""
    if not 30 <= browser_timeout_seconds <= 3600:
        raise ValueError("browser_timeout_seconds harus di antara 30 dan 3600 detik.")
    data = load_run_report_data(database_path, run_id)
    run = data["run"]
    if run["status"] != "RUNNING":
        raise ValueError(f"Run harus berstatus RUNNING, bukan {run['status']}.")
    completed = {
        (item["article_id"], item["query_type"])
        for item in data["search_observations"]
    }
    total = len(data["articles"]) * len(QueryType)
    saved = 0
    pending = [
        (article, query_type, query_text)
        for article in data["articles"]
        for query_type, query_text in build_article_queries(article)
        if (article["id"], query_type.value) not in completed
    ]
    if not pending:
        return 0, False

    root = Path(evidence_dir) / _safe_name(run_id)
    output_fn("Chromium akan dibuka dalam Guest session sementara.")
    output_fn("Program TIDAK mengirim kueri ke Google. Ketik setiap query sendiri di browser.")
    output_fn("Setelah hasil tampil, screenshot akan diambil otomatis.")
    try:
        session_context = session_factory()
        with session_context as session:
            for index, (article, query_type, query_text) in enumerate(pending, start=1):
                output_fn("\n" + "=" * 68)
                output_fn(f"Progres: {index}/{len(pending)} query tersisa ({total} total)")
                output_fn(f"Artikel: {article['title']} ({article['id']})")
                output_fn(f"Jenis  : {query_type.value}")
                output_fn(f"Masukkan query ini secara manual di Chromium Guest:")
                output_fn(query_text)
                command = input_fn("Tekan Enter untuk mulai menunggu SERP, atau q untuk jeda: ")
                if command.strip().lower() == "q":
                    return saved, True
                page, state = session.wait_for_search(query_text, browser_timeout_seconds)
                if state == "TIMEOUT":
                    output_fn("Waktu tunggu habis. Tidak ada observasi yang disimpan.")
                    return saved, True

                stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
                filename = f"{_safe_name(article['id'])}_{query_type.value.lower()}_{stamp}.png"
                screenshot_path = session.screenshot(page, root / filename)
                if state == "BLOCKED":
                    result = {
                        "status": "BLOCKED", "organic_count": 0, "position": None,
                        "matched_url": None, "confidence": 1.0,
                        "notes": "Google menampilkan halaman /sorry; proses dihentikan.",
                    }
                    ocr_text, ocr_confidence, analysis = "", 0.0, {"page_type": "CAPTCHA"}
                else:
                    ocr_text, ocr_confidence = ocr_fn(screenshot_path)
                    if re.search(
                        r"unusual traffic|not a robot|verify you are human|captcha|access denied",
                        ocr_text,
                        re.IGNORECASE,
                    ):
                        result = {
                            "status": "BLOCKED", "organic_count": 0, "position": None,
                            "matched_url": None, "confidence": ocr_confidence,
                            "notes": "OCR mendeteksi CAPTCHA atau access denied.",
                        }
                        analysis = {"page_type": "CAPTCHA"}
                    else:
                        analysis = analyzer_fn(
                            screenshot_path, ocr_text, model=model, ollama_url=ollama_url
                        )
                        result = evaluate_serp_analysis(analysis, ocr_text, article["url"])
                        result["confidence"] = round(
                            min(result["confidence"], ocr_confidence), 4
                        )
                status = result["status"]
                observation = SearchObservation(
                    article_id=article["id"],
                    query_type=query_type,
                    query_text=query_text,
                    status=status,
                    pages_inspected=1 if state == "SERP" else 0,
                    organic_results_inspected=result["organic_count"],
                    target_position=result["position"],
                    target_page=1 if result["position"] is not None else None,
                    matched_url=result["matched_url"],
                    search_url=build_google_search_url(query_text, run["locale"]),
                    screenshot_path=str(screenshot_path),
                    confidence=result["confidence"],
                    ocr_text=ocr_text[:20000],
                    analysis_json=json.dumps(
                        {"vlm": analysis, "decision": {
                            "status": str(status), "organic_count": result["organic_count"],
                            "position": result["position"], "confidence": result["confidence"],
                        }},
                        ensure_ascii=False,
                    ),
                )
                notes = (
                    f"{result['notes']} OCR confidence={ocr_confidence:.2f}; "
                    f"VLM={model}; bukti={screenshot_path}"
                )
                save_search_observation(database_path, run_id, observation, notes=notes)
                saved += 1
                output_fn(f"Observasi tersimpan: {status}; bukti: {screenshot_path}")
                if status == "BLOCKED":
                    output_fn("Google membatasi akses. Tidak ada retry atau bypass.")
                    return saved, True
    except KeyboardInterrupt:
        raise
    except Exception:
        LOGGER.exception("SERP capture gagal; observasi sebelumnya tetap tersimpan.")
        raise
    return saved, False
