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
    load_page_completed_article_ids,
    set_report_path,
)

_QUERY_TYPES_PER_ARTICLE = 3


def _search_progress(database_path: str | Path, run_id: str) -> tuple[int, int]:
    articles = load_run_articles(database_path, run_id)
    with connect_database(database_path) as connection:
        rows = connection.execute(
            """SELECT article_id, COUNT(DISTINCT query_type) AS completed
            FROM search_observations WHERE run_id=? GROUP BY article_id""", (run_id,)
        ).fetchall()
    completed = sum(min(row["completed"], _QUERY_TYPES_PER_ARTICLE) for row in rows)
    return completed, len(articles) * _QUERY_TYPES_PER_ARTICLE


def _page_progress(database_path: str | Path, run_id: str) -> tuple[int, int]:
    articles = load_run_articles(database_path, run_id)
    completed = load_page_completed_article_ids(database_path, run_id)
    return len(completed), len(articles)


def run_workflow(
    database_path: str | Path, run_id: str, *,
    report_path: str | Path | None = None,
    browser_timeout_seconds: int = 600,
    model: str = "qwen3-vl:4b",
    ollama_url: str = "http://127.0.0.1:11434",
    evidence_dir: str | Path = "data/evidence",
    headless: bool = True, timeout_ms: int = 30_000,
) -> dict[str, int | bool | str]:
    """Run or resume Guest SERP capture, page QA, and report generation."""
    data = load_run_report_data(database_path, run_id)
    if data["run"]["status"] != "RUNNING":
        raise ValueError(f"Workflow hanya menerima run berstatus RUNNING, bukan {data['run']['status']}.")
    destination = Path(report_path or f"reports/{run_id}.txt")
    saved, paused = run_manual_capture(
        str(database_path), run_id, browser_timeout_seconds=browser_timeout_seconds,
        model=model, ollama_url=ollama_url, evidence_dir=evidence_dir,
    )
    completed, expected = _search_progress(database_path, run_id)
    if paused or completed < expected:
        destination = write_run_report(database_path, run_id, destination)
        set_report_path(database_path, run_id, str(destination))
        return {"status": "PAUSED", "search_saved": saved, "search_completed": completed,
                "search_expected": expected, "page_saved": 0, "page_failed": 0}
    page_saved, page_failed = run_page_qa(
        str(database_path), run_id, headless=headless, timeout_ms=timeout_ms
    )
    page_completed, page_expected = _page_progress(database_path, run_id)
    if page_completed < page_expected:
        destination = write_run_report(database_path, run_id, destination)
        set_report_path(database_path, run_id, str(destination))
        return {"status": "INCOMPLETE", "search_saved": saved, "search_completed": completed,
                "search_expected": expected, "page_saved": page_saved, "page_failed": page_failed,
                "page_completed": page_completed, "page_expected": page_expected}
    finish_run(database_path, run_id, status="COMPLETED", report_path=str(destination))
    write_run_report(database_path, run_id, destination)
    return {"status": "COMPLETED", "search_saved": saved, "search_completed": completed,
            "search_expected": expected, "page_saved": page_saved, "page_failed": page_failed,
            "page_completed": page_completed, "page_expected": page_expected}
