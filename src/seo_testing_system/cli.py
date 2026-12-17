"""Command-line interface for the project foundation."""

import argparse
import logging
import sqlite3
import sys

from seo_testing_system import __version__
from seo_testing_system.config import APP_NAME
from seo_testing_system.input.csv_reader import CSVValidationError, load_articles
from seo_testing_system.storage.database import initialize_database


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="seo-test",
        description=f"{APP_NAME} — validasi input dan siapkan database lokal.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validasi file CSV artikel.")
    validate.add_argument("--input", required=True, help="Path file CSV.")

    init_db = subparsers.add_parser("init-db", help="Buat database SQLite lokal.")
    init_db.add_argument("--db", default="data/seo_testing.db", help="Path database.")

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

    return 2


if __name__ == "__main__":
    sys.exit(main())
