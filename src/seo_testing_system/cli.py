"""Command-line interface for SEO observations and article QA."""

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


def _add_serp_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--browser-timeout-seconds", type=int, default=600,
                        help="Batas menunggu operator membuka SERP (30–3600 detik).")
    parser.add_argument("--model", default="qwen3-vl:4b", help="Model VLM Ollama lokal.")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434",
                        help="Base URL Ollama lokal.")
    parser.add_argument("--evidence-dir", default="data/evidence",
                        help="Direktori screenshot bukti lokal.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="seo-test",
        description=f"{APP_NAME} — observasi SERP visual dan page QA.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="Validasi file CSV artikel.")
    validate.add_argument("--input", required=True)
    init_db = commands.add_parser("init-db", help="Siapkan database SQLite.")
    init_db.add_argument("--db", default="data/seo_testing.db")
    start = commands.add_parser("create-run", help="Simpan artikel dan buat run.")
    start.add_argument("--input", required=True)
    start.add_argument("--db", default="data/seo_testing.db")
    start.add_argument("--run-id")
    start.add_argument("--locale", default="id-ID")
    start.add_argument("--pages", type=int, default=10)
    search = commands.add_parser("search-run", help="Observasi SERP melalui Chromium Guest.")
    search.add_argument("--db", default="data/seo_testing.db")
    search.add_argument("--run-id", required=True)
    _add_serp_options(search)
    page = commands.add_parser("page-qa", help="Periksa halaman milik sendiri/authorized.")
    page.add_argument("--db", default="data/seo_testing.db")
    page.add_argument("--run-id", required=True)
    page.add_argument("--headed", action="store_true")
    page.add_argument("--timeout-ms", type=int, default=30000)
    workflow = commands.add_parser("workflow", help="Jalankan atau lanjutkan seluruh workflow.")
    workflow.add_argument("--db", default="data/seo_testing.db")
    workflow.add_argument("--run-id", required=True)
    workflow.add_argument("--report")
    _add_serp_options(workflow)
    workflow.add_argument("--headed", action="store_true")
    workflow.add_argument("--timeout-ms", type=int, default=30000)
    report = commands.add_parser("report", help="Buat laporan TXT.")
    report.add_argument("--db", default="data/seo_testing.db")
    report.add_argument("--run-id", required=True)
    report.add_argument("--output")
    report.add_argument("--timezone", default="Asia/Jakarta")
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
            run_id = create_run(args.db, articles, __version__, args.locale, args.pages, args.run_id)
        except (CSVValidationError, OSError, sqlite3.Error, ValueError) as exc:
            logging.error("Gagal membuat run: %s", exc)
            return 2
        logging.info("Run dibuat: %s (%d artikel).", run_id, len(articles))
        return 0
    if args.command == "search-run":
        try:
            saved, paused = run_manual_capture(
                args.db, args.run_id, browser_timeout_seconds=args.browser_timeout_seconds,
                model=args.model, ollama_url=args.ollama_url, evidence_dir=args.evidence_dir,
            )
        except KeyboardInterrupt:
            logging.warning("Dihentikan. Observasi yang telah tersimpan tetap aman.")
            return 130
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
            logging.error("Gagal menjalankan observasi SERP: %s", exc)
            return 2
        logging.info("Observasi tersimpan: %d; dijeda: %s", saved, paused)
        return 0
    if args.command == "page-qa":
        try:
            saved, failed = run_page_qa(args.db, args.run_id, headless=not args.headed,
                                        timeout_ms=args.timeout_ms)
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
            logging.error("Gagal menjalankan page QA: %s", exc)
            return 2
        logging.info("Page QA tersimpan: %d; gagal/tidak lengkap: %d.", saved, failed)
        return 0 if failed == 0 else 1
    if args.command == "workflow":
        try:
            result = run_workflow(
                args.db, args.run_id, report_path=args.report,
                browser_timeout_seconds=args.browser_timeout_seconds, model=args.model,
                ollama_url=args.ollama_url, evidence_dir=args.evidence_dir,
                headless=not args.headed, timeout_ms=args.timeout_ms,
            )
        except KeyboardInterrupt:
            logging.warning("Workflow dihentikan. Hasil tersimpan tetap aman.")
            return 130
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
            logging.error("Workflow gagal: %s", exc)
            return 2
        logging.info("Workflow %s | SERP %d/%d | Page QA tersimpan %d; gagal %d.",
            result["status"], result["search_completed"], result["search_expected"],
            result["page_saved"], result["page_failed"])
        if result["status"] == "PAUSED":
            return 0
        return 0 if result["status"] == "COMPLETED" and result["page_failed"] == 0 else 1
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
