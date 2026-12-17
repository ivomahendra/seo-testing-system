"""End-to-end orchestration for one resumable SEO test run."""

from pathlib import Path

from seo_testing_system.browser.page_qa import run_page_qa
from seo_testing_system.reporting.txt_report import write_run_report
from seo_testing_system.search.manual_capture import run_manual_capture
from seo_testing_system.storage.repository import (
    connect_database,
    finish_run,
    load_run_articles,
    load_run_report_data,
    set_report_path,
)

_QUERY_TYPES_PER_ARTICLE = 3


def _search_progress(database_path: str | Path, run_id: str) -> tuple[int, int]:
    """Return saved distinct query observations and the expected total."""
    articles = load_run_articles(database_path, run_id)
    with connect_database(database_path) as connection:
        rows = connection.execute(
            """
            SELECT article_id, COUNT(DISTINCT query_type) AS completed
            FROM search_observations
            WHERE run_id = ?
            GROUP BY article_id
            """,
            (run_id,),
        ).fetchall()
    completed = sum(min(row["completed"], _QUERY_TYPES_PER_ARTICLE) for row in rows)
    return completed, len(articles) * _QUERY_TYPES_PER_ARTICLE


def _page_progress(database_path: str | Path, run_id: str) -> tuple[int, int]:
    """Count articles with at least one persisted page QA result."""
    articles = load_run_articles(database_path, run_id)
    with connect_database(database_path) as connection:
        row = connection.execute(
            """
            SELECT COUNT(DISTINCT article_id)
            FROM page_checks WHERE run_id = ?
            """,
            (run_id,),
        ).fetchone()
    return int(row[0]), len(articles)


def run_workflow(
    database_path: str | Path,
    run_id: str,
    *,
    report_path: str | Path | None = None,
    open_browser: bool = True,
    delay_seconds: float = 30,
    headless: bool = True,
    timeout_ms: int = 30_000,
) -> dict[str, int | bool | str]:
    """Run or resume SERP capture, page QA, and final report generation.

    A paused SERP capture leaves the run RUNNING and produces an interim report.
    Page QA is started only after all three observations per article are saved.
    Existing page QA results are retained and skipped on subsequent attempts.
    """
    data = load_run_report_data(database_path, run_id)
    run_status = data["run"]["status"]
    if run_status != "RUNNING":
        message = "Workflow hanya menerima run berstatus RUNNING, bukan {}."
        raise ValueError(message.format(run_status))

    destination = Path(report_path or f"reports/{run_id}.txt")
    search_saved, paused = run_manual_capture(
        str(database_path),
        run_id,
        open_browser=open_browser,
        delay_seconds=delay_seconds,
    )
    search_completed, search_expected = _search_progress(database_path, run_id)

    if paused or search_completed < search_expected:
        destination = write_run_report(database_path, run_id, destination)
        set_report_path(database_path, run_id, str(destination))
        return {
            "status": "PAUSED",
            "search_saved": search_saved,
            "search_completed": search_completed,
            "search_expected": search_expected,
            "page_saved": 0,
            "page_failed": 0,
        }

    page_saved, page_failed = run_page_qa(
        str(database_path),
        run_id,
        headless=headless,
        timeout_ms=timeout_ms,
    )
    page_completed, page_expected = _page_progress(database_path, run_id)
    if page_completed < page_expected:
        destination = write_run_report(database_path, run_id, destination)
        set_report_path(database_path, run_id, str(destination))
        return {
            "status": "INCOMPLETE",
            "search_saved": search_saved,
            "search_completed": search_completed,
            "search_expected": search_expected,
            "page_saved": page_saved,
            "page_failed": page_failed,
        }

    # Persist the terminal state before rendering so the final report shows it.
    finish_run(database_path, run_id, status="COMPLETED", report_path=str(destination))
    destination = write_run_report(database_path, run_id, destination)
    return {
        "status": "COMPLETED",
        "search_saved": search_saved,
        "search_completed": search_completed,
        "search_expected": search_expected,
        "page_saved": page_saved,
        "page_failed": page_failed,
    }
