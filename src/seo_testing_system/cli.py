"""Command-line interface for local SEO test preparation and reports."""

import argparse
import logging
import sqlite3
import sys

from seo_testing_system import __version__
from seo_testing_system.browser.page_qa import run_page_qa
from seo_testing_system.config import APP_NAME
from seo_testing_system.input.csv_reader import CSVValidationError, load_articles
from seo_testing_system.reporting.txt_report import write_run_report
from seo_testing_system.search.manual_capture import run_manual_capture
from seo_testing_system.storage.database import initialize_database
from seo_testing_system.storage.repository import create_run, set_report_path
from seo_testing_system.workflow import run_workflow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="seo-test",
        description=f"{APP_NAME} — validasi input, simpan run, dan buat laporan.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validasi file CSV artikel.")
    validate.add_argument("--input", required=True, help="Path file CSV.")

    init_db = subparsers.add_parser("init-db", help="Buat atau perbarui database SQLite lokal.")
    init_db.add_argument("--db", default="data/seo_testing.db", help="Path database.")

    start = subparsers.add_parser("create-run", help="Simpan artikel dan buat run manual.")
    start.add_argument("--input", required=True, help="Path file CSV artikel.")
    start.add_argument("--db", default="data/seo_testing.db", help="Path database.")
    start.add_argument("--run-id", help="ID run opsional; dibuat otomatis jika tidak diisi.")
    start.add_argument("--locale", default="id-ID", help="Locale pengamatan (default: id-ID).")
    start.add_argument("--pages", type=int, default=10, help="Batas halaman SERP (1–10).")

    search = subparsers.add_parser(
        "search-run", help="Catat hasil Google SERP secara manual berbantuan browser."
    )
    search.add_argument("--db", default="data/seo_testing.db", help="Path database.")
    search.add_argument("--run-id", required=True, help="ID run yang akan diproses.")
    search.add_argument("--no-open", action="store_true", help="Jangan buka browser otomatis.")
    search.add_argument(
        "--delay-seconds",
        type=float,
        default=30,
        metavar="SECONDS",
        help="Waktu pemeriksaan manual per query dalam detik (0–3600; default: 30).",
    )

    page_qa = subparsers.add_parser(
        "page-qa", help="Periksa halaman artikel milik sendiri dengan Chromium."
    )
    page_qa.add_argument("--db", default="data/seo_testing.db", help="Path database.")
    page_qa.add_argument("--run-id", required=True, help="ID run yang akan diperiksa.")
    page_qa.add_argument("--headed", action="store_true", help="Tampilkan jendela Chromium.")
    page_qa.add_argument("--timeout-ms", type=int, default=30000, help="Timeout navigasi.")

    workflow = subparsers.add_parser(
        "workflow", help="Jalankan atau lanjutkan seluruh workflow SEO untuk satu run."
    )
    workflow.add_argument("--db", default="data/seo_testing.db", help="Path database.")
    workflow.add_argument("--run-id", required=True, help="ID run yang akan diproses.")
    workflow.add_argument("--report", help="Path output laporan TXT.")
    workflow.add_argument(
        "--no-open", action="store_true", help="Jangan buka browser SERP otomatis."
    )
    workflow.add_argument(
        "--delay-seconds", type=float, default=30, metavar="SECONDS",
        help="Waktu pemeriksaan manual per query dalam detik (0–3600; default: 30).",
    )
    workflow.add_argument("--headed", action="store_true", help="Tampilkan jendela Chromium.")
    workflow.add_argument("--timeout-ms", type=int, default=30000, help="Timeout navigasi.")

    report = subparsers.add_parser("report", help="Buat laporan TXT dari run tersimpan.")
    report.add_argument("--db", default="data/seo_testing.db", help="Path database.")
    report.add_argument("--run-id", required=True, help="ID run yang akan dilaporkan.")
    report.add_argument("--output", help="Path output TXT.")
    report.add_argument("--timezone", default="Asia/Jakarta", help="Zona waktu tampilan.")

    return parser


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_parser().parse_args()
    if args.command == "validate":
        try:
            articles = load_articles(args.input)
        except CSVValidationError as exc:
            logging.error("%s", exc)
            return 2
        logging.info("Valid: %d artikel siap diproses.", len(articles))
        for article in articles:
            logging.info("- %s | %s | keyword: %s", article.id, article.url, article.keyword)
        return 0

    if args.command == "init-db":
        try:
            initialize_database(args.db)
        except (OSError, sqlite3.Error) as exc:
            logging.error("Gagal menyiapkan database: %s", exc)
            return 2
        logging.info("Database siap: %s", args.db)
        return 0

    if args.command == "create-run":
        try:
            articles = load_articles(args.input)
            initialize_database(args.db)
            run_id = create_run(
                args.db,
                articles,
                app_version=__version__,
                locale=args.locale,
                search_scope_pages=args.pages,
                run_id=args.run_id,
            )
        except (CSVValidationError, OSError, sqlite3.Error, ValueError) as exc:
            logging.error("Gagal membuat run: %s", exc)
            return 2
        logging.info("Run dibuat: %s (%d artikel).", run_id, len(articles))
        return 0

    if args.command == "search-run":
        try:
            saved, stopped = run_manual_capture(
                args.db,
                args.run_id,
                open_browser=not args.no_open,
                delay_seconds=args.delay_seconds,
            )
        except KeyboardInterrupt:
            logging.warning("Dihentikan pengguna. Observasi yang sudah tersimpan tetap aman.")
            return 130
        except (OSError, sqlite3.Error, ValueError) as exc:
            logging.error("Gagal menjalankan observasi SERP: %s", exc)
            return 2
        logging.info("Observasi baru tersimpan: %d.", saved)
        if stopped:
            logging.info(
                "Run dihentikan sebelum seluruh query selesai; "
                "jalankan kembali untuk melanjutkan."
            )
        else:
            logging.info("Seluruh query yang tersisa sudah diproses.")
        return 0

    if args.command == "page-qa":
        try:
            saved, failed = run_page_qa(
                args.db,
                args.run_id,
                headless=not args.headed,
                timeout_ms=args.timeout_ms,
            )
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
            logging.error("Gagal menjalankan page QA: %s", exc)
            return 2
        logging.info("Page QA tersimpan: %d; gagal/tidak lengkap: %d.", saved, failed)
        return 0 if failed == 0 else 1

    if args.command == "workflow":
        try:
            result = run_workflow(
                args.db, args.run_id, report_path=args.report,
                open_browser=not args.no_open, delay_seconds=args.delay_seconds,
                headless=not args.headed, timeout_ms=args.timeout_ms,
            )
        except KeyboardInterrupt:
            logging.warning("Workflow dihentikan. Hasil yang sudah tersimpan tetap aman.")
            return 130
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
            logging.error("Workflow gagal: %s", exc)
            return 2
        logging.info(
            "Workflow %s | SERP %d/%d query | Page QA tersimpan %d; gagal %d.",
            result["status"], result["search_completed"], result["search_expected"],
            result["page_saved"], result["page_failed"],
        )
        return 0 if result["status"] in {"COMPLETED", "PAUSED"} else 1

    if args.command == "report":
        output = args.output or f"reports/{args.run_id}.txt"
        try:
            destination = write_run_report(args.db, args.run_id, output, args.timezone)
            set_report_path(args.db, args.run_id, str(destination))
        except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
            logging.error("Gagal membuat laporan: %s", exc)
            return 2
        logging.info("Laporan dibuat: %s", destination)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
