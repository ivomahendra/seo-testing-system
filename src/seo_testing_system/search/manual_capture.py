"""Screenshot-based SERP observation in a disposable Chromium Guest session."""

import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from seo_testing_system.browser.guest_session import GuestSerpSession
from seo_testing_system.models import ObservationStatus, QueryType, SearchObservation
from seo_testing_system.search.ocr import extract_ocr_text
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url
from seo_testing_system.search.vision_analyzer import analyze_screenshot, evaluate_serp_analysis
from seo_testing_system.storage.repository import load_run_report_data, save_search_observation

Input = Callable[[str], str]
Output = Callable[[str], None]


def _safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_")[:80] or "item"


def run_manual_capture(
    database_path: str, run_id: str, *,
    browser_timeout_seconds: int = 600, model: str = "qwen3-vl:4b",
    ollama_url: str = "http://127.0.0.1:11434",
    evidence_dir: str | Path = "data/evidence",
    input_fn: Input = input, output_fn: Output = print,
    session_factory=GuestSerpSession, ocr_fn=extract_ocr_text,
    analyzer_fn=analyze_screenshot,
) -> tuple[int, bool]:
    """Observe pending queries; Google searches and pagination are initiated manually."""
    if not 30 <= browser_timeout_seconds <= 3600:
        raise ValueError("browser_timeout_seconds harus di antara 30 dan 3600 detik.")
    data = load_run_report_data(database_path, run_id)
    run = data["run"]
    if run["status"] != "RUNNING":
        raise ValueError(f"Run harus berstatus RUNNING, bukan {run['status']}.")
    if any(item["status"] == ObservationStatus.BLOCKED.value
           for item in data["search_observations"]):
        output_fn(
            "Run ini sudah memiliki observasi BLOCKED. Pencarian tidak dilanjutkan; "
            "buat run baru hanya setelah akses Google pulih."
        )
        return 0, True
    completed = {(item["article_id"], item["query_type"]) for item in data["search_observations"]}
    total = len(data["articles"]) * len(QueryType)
    pending = [
        (article, kind, query)
        for article in data["articles"] for kind, query in build_article_queries(article)
        if (article["id"], kind.value) not in completed
    ]
    if not pending:
        return 0, False
    max_pages = int(run["search_scope_pages"])
    root = Path(evidence_dir) / _safe_name(run_id)
    output_fn("Chromium Guest sementara akan dibuka.")
    output_fn("Program tidak mengirim kueri ke Google. Ketik query yang ditampilkan secara manual.")
    output_fn("Screenshot diambil otomatis; perpindahan halaman hasil juga dilakukan manual.")
    saved = 0
    pause_after_current = False
    with session_factory() as session:
        for index, (article, query_type, query_text) in enumerate(pending, start=1):
            output_fn("\n" + "=" * 68)
            output_fn(f"Progres: query tersisa {index}/{len(pending)} ({total} total)")
            output_fn(f"Artikel: {article['title']} ({article['id']})")
            output_fn(f"Jenis  : {query_type.value}")
            output_fn("Buka google.co.id di Chromium Guest, lalu masukkan query berikut secara manual:")
            output_fn(query_text)
            if input_fn("Tekan Enter untuk menunggu SERP, atau q untuk jeda: ").strip().lower() == "q":
                return saved, True

            page_index = 1
            organic_before = 0
            screenshots = []
            page_records = []
            ocr_parts = []
            confidence_values = []
            final_result = None
            while page_index <= max_pages:
                page, state = session.wait_for_search(
                    query_text, browser_timeout_seconds, expected_start=(page_index - 1) * 10
                )
                if state == "TIMEOUT":
                    if page_index == 1:
                        output_fn("Waktu tunggu habis; query ini belum memiliki observasi.")
                        return saved, True
                    output_fn("Halaman berikutnya tidak terdeteksi; menyimpan cakupan yang telah diamati.")
                    if final_result is not None:
                        final_result["organic_count"] = organic_before
                    break

                stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
                filename = (
                    f"{_safe_name(article['id'])}_{query_type.value.lower()}_"
                    f"page{page_index}_{stamp}.png"
                )
                screenshot_path = session.screenshot(page, root / filename)
                screenshots.append(str(screenshot_path))
                if state == "BLOCKED":
                    final_result = {
                        "status": ObservationStatus.BLOCKED, "organic_count": organic_before,
                        "position": None, "matched_url": None, "confidence": 1.0,
                        "notes": "Google menampilkan halaman pembatasan /sorry.",
                    }
                    page_records.append({"page": page_index, "screenshot": str(screenshot_path),
                                         "page_type": "CAPTCHA"})
                    break

                ocr_text, ocr_confidence = ocr_fn(screenshot_path)
                ocr_parts.append(ocr_text[:20000])
                confidence_values.append(ocr_confidence)
                if re.search(r"unusual traffic|not a robot|verify.*human|captcha|access denied|"
                             r"lalu lintas yang tidak biasa|bukan robot|akses ditolak",
                             ocr_text, re.IGNORECASE):
                    final_result = {
                        "status": ObservationStatus.BLOCKED, "organic_count": organic_before,
                        "position": None, "matched_url": None, "confidence": ocr_confidence,
                        "notes": "OCR mendeteksi CAPTCHA atau access denied.",
                    }
                    page_records.append({"page": page_index, "screenshot": str(screenshot_path),
                                         "page_type": "CAPTCHA"})
                    break

                analysis = analyzer_fn(screenshot_path, ocr_text, model=model, ollama_url=ollama_url)
                result = evaluate_serp_analysis(
                    analysis, ocr_text, article["url"],
                    measure_position=query_type != QueryType.URL_DIAGNOSTIC,
                )
                if ocr_confidence < 0.50 and result["status"] != ObservationStatus.BLOCKED:
                    result.update(status=ObservationStatus.INCONCLUSIVE, position=None,
                                  matched_url=None, notes="Confidence OCR terlalu rendah.")
                page_records.append({
                    "page": page_index, "screenshot": str(screenshot_path),
                    "ocr_text": ocr_text[:20000], "ocr_confidence": ocr_confidence,
                    "vlm": analysis, "decision": {
                        "status": str(result["status"]), "organic_count": result["organic_count"],
                        "local_position": result["position"], "confidence": result["confidence"],
                    },
                })
                if result["status"] == ObservationStatus.FOUND:
                    if result["position"] is not None:
                        result["position"] += organic_before
                    result["organic_count"] += organic_before
                    final_result = result
                    break
                result["organic_count"] += organic_before
                final_result = result
                if result["status"] != ObservationStatus.NOT_FOUND_IN_SCOPE:
                    break
                organic_before = result["organic_count"]
                if page_index >= max_pages:
                    break
                command = input_fn(
                    f"Target belum ditemukan. Untuk halaman {page_index + 1}, "
                    "buka halaman berikutnya di Chromium lalu tekan Enter; q untuk selesai: "
                ).strip().lower()
                if command == "q":
                    pause_after_current = True
                    break
                page_index += 1

            if final_result is None:
                continue
            all_ocr = "\n".join(ocr_parts)
            combined_confidence = min(confidence_values) if confidence_values else final_result["confidence"]
            status = final_result["status"]
            target_page = page_index if status == ObservationStatus.FOUND else None
            observation = SearchObservation(
                article_id=article["id"], query_type=query_type, query_text=query_text,
                status=status, pages_inspected=len(screenshots),
                organic_results_inspected=final_result["organic_count"],
                target_position=final_result["position"], target_page=target_page,
                matched_url=final_result["matched_url"],
                search_url=build_google_search_url(query_text, run["locale"]),
                screenshot_path=json.dumps(screenshots, ensure_ascii=False),
                confidence=round(min(final_result["confidence"], combined_confidence), 4),
                ocr_text=all_ocr[:20000],
                analysis_json=json.dumps({"pages": page_records, "decision": {
                    "status": str(status), "organic_count": final_result["organic_count"],
                    "position": final_result["position"], "target_page": target_page,
                    "confidence": final_result["confidence"],
                }}, ensure_ascii=False),
            )
            notes = (
                f"{final_result['notes']} Halaman diamati={len(screenshots)}/{max_pages}; "
                f"VLM={model}; bukti lokal disimpan."
            )
            save_search_observation(database_path, run_id, observation, notes=notes)
            saved += 1
            output_fn(f"Observasi tersimpan: {status}; halaman diamati: {len(screenshots)}.")
            if status == ObservationStatus.BLOCKED:
                output_fn("Google membatasi akses. Program berhenti tanpa retry atau bypass.")
                return saved, True
            if pause_after_current:
                return saved, True
    return saved, False
