"""Sequential, human-assisted SERP observation and persistence."""

import time
from dataclasses import replace
import webbrowser
from collections.abc import Callable

from seo_testing_system.models import ObservationStatus, QueryType, SearchObservation
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url
from seo_testing_system.search.url_matcher import urls_match
from seo_testing_system.storage.repository import load_run_report_data, save_search_observation

Input = Callable[[str], str]
Output = Callable[[str], None]
Sleep = Callable[[float], None]


def _ask_int(
    prompt: str,
    minimum: int = 0,
    maximum: int | None = None,
    input_fn: Input = input,
    output_fn: Output = print,
) -> int | None:
    """Ask for an integer; q safely stops the current run at every prompt."""
    while True:
        raw = input_fn(prompt).strip()
        if raw.lower() == "q":
            return None
        try:
            value = int(raw)
        except ValueError:
            output_fn("Masukkan bilangan bulat yang valid, atau q untuk berhenti.")
            continue
        if value < minimum or (maximum is not None and value > maximum):
            limit = f" sampai {maximum}" if maximum is not None else " atau lebih"
            output_fn(f"Nilai harus {minimum}{limit}, atau q untuk berhenti.")
            continue
        return value


def _capture_one(
    article_id: str,
    article_url: str,
    query_type: QueryType,
    query_text: str,
    scope: int,
    input_fn: Input,
    output_fn: Output,
) -> tuple[SearchObservation, str | None] | None:
    """Collect one observation. Returning None means the operator requested a pause."""
    choices = {
        "f": ObservationStatus.FOUND,
        "n": ObservationStatus.NOT_FOUND_IN_SCOPE,
        "b": ObservationStatus.BLOCKED,
        "i": ObservationStatus.INCONCLUSIVE,
    }
    while True:
        prompt = (
            "Status [f=found, n=tidak ditemukan, b=blocked, "
            "i=inkonklusif, q=berhenti]: "
        )
        choice = input_fn(prompt).strip().lower()
        if choice == "q":
            return None
        if choice in choices:
            status = choices[choice]
            break
        output_fn("Pilihan tidak dikenal. Masukkan f, n, b, i, atau q.")

    min_pages = (
        1
        if status in {ObservationStatus.FOUND, ObservationStatus.NOT_FOUND_IN_SCOPE}
        else 0
    )
    pages = _ask_int(
        f"Jumlah halaman yang benar-benar diperiksa (0-{scope}; q=berhenti): ",
        min_pages,
        scope,
        input_fn,
        output_fn,
    )
    if pages is None:
        return None

    page = position = None
    matched_url = None
    notes = None

    if status == ObservationStatus.FOUND:
        page = _ask_int(
            f"Halaman target (1-{pages}; q=berhenti): ",
            1,
            pages,
            input_fn,
            output_fn,
        )
        if page is None:
            return None
        position = _ask_int(
            "Posisi absolut di antara listing organik (mulai 1; q=berhenti): ",
            1,
            input_fn=input_fn,
            output_fn=output_fn,
        )
        if position is None:
            return None
        organic = _ask_int(
            f"Jumlah listing organik yang diperiksa (minimal {position}; q=berhenti): ",
            position,
            input_fn=input_fn,
            output_fn=output_fn,
        )
        if organic is None:
            return None
        candidate_url = input_fn("URL hasil yang ditemukan (q=berhenti): ").strip()
        if candidate_url.lower() == "q":
            return None
        try:
            matches_target = bool(candidate_url) and urls_match(article_url, candidate_url)
        except ValueError:
            matches_target = False
        if not matches_target:
            status = ObservationStatus.INCONCLUSIVE
            notes = (
                "URL kandidat kosong atau tidak valid/berbeda dari URL target; "
                "tidak dihitung sebagai FOUND. "
                f"Kandidat: {candidate_url or '(kosong)' }."
            )
            position = page = None
        else:
            matched_url = candidate_url
        if query_type == QueryType.URL_DIAGNOSTIC and status == ObservationStatus.FOUND:
            extra = (
                "URL diagnostic adalah petunjuk kemunculan, "
                "bukan pengukuran ranking keyword."
            )
            notes = f"{notes}; {extra}" if notes else extra
    else:
        organic = _ask_int(
            "Jumlah listing organik yang benar-benar diperiksa (q=berhenti): ",
            input_fn=input_fn,
            output_fn=output_fn,
        )
        if organic is None:
            return None

    operator_notes = input_fn("Catatan (opsional; q=berhenti): ").strip()
    if operator_notes.lower() == "q":
        return None
    if operator_notes:
        notes = f"{notes}; {operator_notes}" if notes else operator_notes

    observation = SearchObservation(
        article_id=article_id,
        query_type=query_type,
        query_text=query_text,
        status=status,
        pages_inspected=pages,
        organic_results_inspected=organic,
        target_position=position,
        target_page=page,
        matched_url=matched_url,
    )
    return observation, notes


def run_manual_capture(
    database_path: str,
    run_id: str,
    *,
    open_browser: bool = True,
    delay_seconds: float = 0,
    input_fn: Input = input,
    output_fn: Output = print,
    sleep_fn: Sleep = time.sleep,
) -> tuple[int, bool]:
    """Process all pending article queries sequentially and persist each result."""
    if not 0 <= delay_seconds <= 3600:
        raise ValueError("delay_seconds harus di antara 0 dan 3600 detik.")

    data = load_run_report_data(database_path, run_id)
    run = data["run"]
    if run["status"] != "RUNNING":
        raise ValueError(f"Run harus berstatus RUNNING, bukan {run['status']}.")
    scope = int(run["search_scope_pages"])
    completed = {
        (item["article_id"], item["query_type"])
        for item in data["search_observations"]
    }
    total_queries = len(data["articles"]) * len(QueryType)
    saved = 0

    for article_index, article in enumerate(data["articles"]):
        for query_index, (query_type, query_text) in enumerate(
            build_article_queries(article)
        ):
            sequence = article_index * len(QueryType) + query_index + 1
            if (article["id"], query_type.value) in completed:
                continue

            search_url = build_google_search_url(query_text, run["locale"])
            output_fn("\n" + "=" * 68)
            output_fn(f"Progres : query {sequence}/{total_queries}")
            output_fn(f"Artikel : {article['title']} ({article['id']})")
            output_fn(f"Jenis   : {query_type.value}")
            output_fn(f"Query   : {query_text}")
            output_fn(f"URL     : {search_url}")
            output_fn(f"Cakupan : maksimal {scope} halaman")
            output_fn(
                "Periksa listing organik saja; jangan hitung iklan atau modul non-organik."
            )
            output_fn(
                "Jika CAPTCHA/access denied muncul, hentikan pemeriksaan dan pilih BLOCKED."
            )
            if open_browser:
                try:
                    webbrowser.open(search_url, new=2)
                except webbrowser.Error as exc:
                    output_fn(f"Browser tidak dapat dibuka otomatis: {exc}")

            if delay_seconds:
                output_fn(
                    f"Waktu pemeriksaan SERP: {delay_seconds:g} detik. "
                    "Silakan baca dan periksa hasil yang tampil."
                )
                sleep_fn(delay_seconds)

            captured = _capture_one(
                article["id"],
                article["url"],
                query_type,
                query_text,
                scope,
                input_fn,
                output_fn,
            )
            if captured is None:
                return saved, True
            observation, notes = captured
            observation = replace(observation, search_url=search_url)
            save_search_observation(database_path, run_id, observation, notes=notes)
            saved += 1
            output_fn("Observasi tersimpan. Melanjutkan ke query berikutnya.")

    return saved, False
