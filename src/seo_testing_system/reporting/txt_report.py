"""Plain-text report formatting for one stored run."""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from seo_testing_system.storage.repository import load_run_report_data


def _local_time(value: str | None, timezone: str) -> str:
    if not value:
        return "-"
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo("UTC"))
    return parsed.astimezone(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M:%S %Z")


def _display(item: dict, key: str) -> str:
    value = item.get(key)
    return str(value) if value is not None else "-"


def render_run_report(data: dict, timezone: str = "Asia/Jakarta") -> str:
    run = data["run"]
    search_config = json.loads(run.get("search_config_json") or "{}")
    environment = json.loads(run.get("environment_metadata_json") or "{}")
    lines = [
        "SEO TESTING SYSTEM — LAPORAN RUN", "=" * 52,
        f"Run ID       : {run['id']}", f"Status       : {run['status']}",
        f"Mulai        : {_local_time(run['started_at'], timezone)}",
        f"Selesai      : {_local_time(run['completed_at'], timezone)}",
        f"Locale       : {run['locale']}",
        f"Cakupan SERP : maksimal {run['search_scope_pages']} halaman per query",
        f"Versi aplikasi: {run['app_version']}",
        f"Google domain : {search_config.get('google_domain', '-')}",
        f"Search hl/gl  : {search_config.get('hl', '-')}/{search_config.get('gl', '-')}",
        f"Hasil/halaman : {search_config.get('results_per_page', '-')}",
        f"Max halaman   : {search_config.get('max_result_pages', '-')}",
        f"Python        : {environment.get('python_version', '-')}",
        f"Implementasi  : {environment.get('python_implementation', '-')}",
        f"OS            : {environment.get('operating_system', '-')}",
        f"OS release    : {environment.get('os_release', '-')}",
        f"Arsitektur    : {environment.get('machine', '-')}", "",
        "DAFTAR ARTIKEL DALAM RUN", "-" * 52,
    ]
    for article in data["articles"]:
        lines.append(f"- {article['id']} | {article['title']} | keyword: {article['keyword']} | {article['url']}")
    lines.extend(["", "HASIL PENCARIAN", "-" * 52])
    observations = data["search_observations"]
    if not observations:
        lines.append("Belum ada observasi pencarian yang tersimpan.")
    for item in observations:
        lines.extend([
            f"Artikel      : {item['article_title']} ({item['article_id']})",
            f"Keyword      : {item['keyword']}", f"Jenis query  : {item['query_type']}",
            f"Query        : {item['query_text']}", f"Search URL   : {item.get('search_url') or '-'}",
            f"Status       : {item['status']}", f"Halaman dicek: {item['pages_inspected']}",
            f"Hasil organik terverifikasi: {item['organic_results_inspected']}",
            f"Posisi       : {item['target_position'] or '-'}",
            f"Halaman target: {item['target_page'] or '-'}",
            f"URL cocok    : {item['matched_url'] or '-'}",
            f"Confidence   : {_display(item, 'confidence')}",
            f"Screenshot   : {item.get('screenshot_path') or '-'}",
            f"OCR text     : {'tersimpan' if item.get('ocr_text') else '-'}",
            f"OCR excerpt  : {(item.get('ocr_text') or '-')[:800]}",
            f"VLM JSON     : {'tersimpan di SQLite' if item.get('analysis_json') else '-'}",
            f"Waktu        : {_local_time(item['observed_at'], timezone)}",
            f"Catatan      : {item['notes'] or '-'}", "",
        ])
    lines.extend(["PEMERIKSAAN HALAMAN", "-" * 52])
    page_checks = data["page_checks"]
    if not page_checks:
        lines.append("Belum ada hasil page QA yang tersimpan.")
    for item in page_checks:
        lines.extend([
            f"Artikel      : {item['article_title']} ({item['article_id']})",
            f"URL input    : {item['article_url']}", f"Status       : {item['status']}",
            f"HTTP         : {item['http_status'] or '-'}", f"Final URL    : {item['final_url'] or '-'}",
            f"Title        : {item['page_title'] or '-'}", f"Canonical    : {item['canonical_url'] or '-'}",
            f"Meta desc.      : {_display(item, 'meta_description')}",
            f"Jumlah H1       : {_display(item, 'h1_count')}", f"Jumlah kata     : {_display(item, 'word_count')}",
            f"Estimasi baca   : {_display(item, 'estimated_reading_minutes')} menit",
            f"Gambar          : {_display(item, 'image_count')}",
            f"Gambar rusak    : {_display(item, 'images_broken')}",
            f"Gambar tanpa alt: {_display(item, 'images_missing_alt')}",
            f"Internal link   : {_display(item, 'internal_link_count')}",
            f"External link   : {_display(item, 'external_link_count')}",
            f"Keyword count   : {_display(item, 'keyword_occurrences')}",
            f"Heading         : {item.get('heading_outline') or '-'}",
            f"Temuan       : {item.get('findings') or '-'}",
            f"Konten ada   : {item['content_detected'] if item['content_detected'] is not None else '-'}",
            f"Waktu        : {_local_time(item['checked_at'], timezone)}", f"Error        : {item['error'] or '-'}", "",
        ])
    # Keep every attempt visible above, but summarize only the latest attempt
    # per article so a recovered PAGE_ERROR does not remain a current failure.
    latest_page_checks = {}
    for item in page_checks:
        latest_page_checks[item["article_id"]] = item
    current_page_checks = list(latest_page_checks.values())
    checked = {
        article_id for article_id, item in latest_page_checks.items()
        if item["status"] != "PAGE_ERROR"
    }
    lines.extend([
        "RINGKASAN DAN BATASAN", "-" * 52,
        f"Artikel dalam run         : {len(data['articles'])}",
        f"Observasi pencarian     : {len(observations)}",
        f"Pemeriksaan halaman     : {len(page_checks)}",
        "Hasil ini merupakan observasi pada waktu dan konfigurasi run ini.",
        "NOT_FOUND_IN_SCOPE tidak berarti NOT_INDEXED; status hanya berlaku pada halaman yang diperiksa.",
        "Page QA yang berhasil tidak membuktikan halaman telah terindeks.",
        "Posisi hanya dihitung dari listing organik yang terverifikasi OCR dan VLM.",
        "Screenshot dan OCR adalah bukti lokal; model lokal dapat salah mengklasifikasikan hasil.",
        "Guest session menghapus profil sementara lokal, bukan log atau riwayat sisi Google.", "",
        "CAKUPAN WORKFLOW", "-" * 52,
        f"Query belum dicatat: {max(0, len(data['articles']) * 3 - len(observations))}",
        f"Artikel belum diperiksa page QA: {max(0, len(data['articles']) - len(checked))}",
        "BLOCKED berarti akses terhalang; program tidak melakukan retry atau bypass.", "",
    ])
    for status in ("FOUND", "NOT_FOUND_IN_SCOPE", "BLOCKED", "INCONCLUSIVE"):
        lines.append(f"SERP {status}: {sum(x['status'] == status for x in observations)}")
    for status in ("PASS", "FAIL", "PAGE_ERROR", "INCONCLUSIVE"):
        lines.append(
            f"PAGE QA terbaru {status}: "
            f"{sum(x['status'] == status for x in current_page_checks)}"
        )
    lines.append(f"Total percobaan Page QA (termasuk riwayat): {len(page_checks)}")
    return "\n".join(lines)


def write_run_report(database_path: str | Path, run_id: str, output_path: str | Path,
                     timezone: str = "Asia/Jakarta") -> Path:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        render_run_report(load_run_report_data(database_path, run_id), timezone),
        encoding="utf-8",
    )
    return destination
