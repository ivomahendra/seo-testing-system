import sys

from seo_testing_system.cli import build_parser, main


def test_search_run_cli_defaults_to_local_qwen3_vl():
    args = build_parser().parse_args(["search-run", "--run-id", "run-1"])
    assert args.model == "qwen3-vl:4b"
    assert args.ollama_url == "http://127.0.0.1:11434"
    assert args.browser_timeout_seconds == 600
    assert args.evidence_dir == "data/evidence"


def test_search_run_cli_calls_visual_capture_without_manual_rank_arguments(monkeypatch):
    calls = {}

    def fake_capture(database_path, run_id, **kwargs):
        calls.update(database_path=database_path, run_id=run_id, **kwargs)
        return 2, False

    monkeypatch.setattr("seo_testing_system.cli.run_manual_capture", fake_capture)
    monkeypatch.setattr(sys, "argv", [
        "seo-test", "search-run", "--db", "test.db", "--run-id", "run-2",
        "--model", "qwen3-vl:4b",
    ])
    assert main() == 0
    assert calls["database_path"] == "test.db"
    assert calls["run_id"] == "run-2"
    assert calls["model"] == "qwen3-vl:4b"
    assert "target_position" not in calls


def test_create_run_cli_persists_validated_csv(tmp_path, monkeypatch):
    csv_path = tmp_path / "articles.csv"
    csv_path.write_text(
        "id,title,url,keyword\na-1,Title,https://example.com/post/,main keyword\n",
        encoding="utf-8",
    )
    database = tmp_path / "seo.db"
    monkeypatch.setattr(sys, "argv", [
        "seo-test", "create-run", "--input", str(csv_path), "--db", str(database),
        "--run-id", "cli-run",
    ])
    assert main() == 0
    import sqlite3

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT status FROM runs WHERE id='cli-run'"
        ).fetchone()
    assert row == ("RUNNING",)


def test_workflow_cli_returns_failure_when_page_qa_has_failures(monkeypatch):
    monkeypatch.setattr("seo_testing_system.cli.run_workflow", lambda *args, **kwargs: {
        "status": "COMPLETED",
        "search_saved": 3,
        "search_completed": 3,
        "search_expected": 3,
        "page_saved": 2,
        "page_failed": 1,
    })
    monkeypatch.setattr(sys, "argv", [
        "seo-test", "workflow", "--db", "test.db", "--run-id", "run-failed-page"
    ])
    assert main() == 1


def test_workflow_cli_returns_success_when_paused_without_failures(monkeypatch):
    monkeypatch.setattr("seo_testing_system.cli.run_workflow", lambda *args, **kwargs: {
        "status": "PAUSED",
        "search_saved": 1,
        "search_completed": 1,
        "search_expected": 3,
        "page_saved": 0,
        "page_failed": 0,
    })
    monkeypatch.setattr(sys, "argv", [
        "seo-test", "workflow", "--db", "test.db", "--run-id", "run-paused"
    ])
    assert main() == 0
